import os
import math
import random
import pygame

pygame.init()
if pygame.mixer.get_init() is None:
    pygame.mixer.init()

# Window and game settings
WIDTH, HEIGHT = 960, 640
FPS = 60
GROUND_Y = 525
MOUSE_ATTACK_RADIUS = 30
ACTOR_CLICK_OFFSET_Y = 35

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Samurai Stickman")
clock = pygame.time.Clock()

FONT = pygame.font.SysFont("segoeui", 22)
SMALL_FONT = pygame.font.SysFont("segoeui", 17)
BIG_FONT = pygame.font.SysFont("segoeui semibold", 42)

BG = (18, 21, 31)
GROUND = (38, 42, 54)
WHITE = (240, 240, 240)
RED = (220, 75, 75)
GOLD = (255, 205, 70)
BLUE = (90, 180, 255)
ORANGE = (255, 125, 45)

# Weapons can be bought in the shop.
WEAPONS = [
    {"name": "Martial Arts", "price": 0,    "damage": 18, "range": 58,  "color": WHITE},
    {"name": "Daggers",      "price": 300,  "damage": 27, "range": 78,  "color": RED},
    {"name": "Long Sword",   "price": 700,  "damage": 40, "range": 105, "color": BLUE},
    {"name": "Katana",       "price": 1200, "damage": 55, "range": 125, "color": WHITE},
    {"name": "Fire Katana",  "price": 2200, "damage": 75, "range": 145, "color": ORANGE},
]

LEVEL_ENEMY_LINES = (
    "ここから先へは、通さん。",
    "その力で、我らに挑むか。",
    "弱き者に、道は開かれぬ。",
    "我らの刃を受けてみよ。",
    "覚悟を決めろ、挑戦者。",
    "この場所がお前の終点だ。",
    "我らの誇りに傷はつけさせぬ。",
    "力の差を思い知らせてやる。",
    "逃げ道など、どこにもない。",
    "その構え、どこまで通じるかな。",
    "我らの前にひざまずけ。",
    "この試練を越えられるものか。",
    "口先ではなく、力で示せ。",
    "まだ立つか。ならば続けよう。",
    "その程度で勝てると思うな。",
    "我らの名を侮るな。",
    "一歩たりとも進ませぬ。",
    "お前の覚悟を試してやる。",
    "刃を交える時が来た。",
    "この一撃を受け止めてみよ。",
    "強さだけが、この場の掟だ。",
    "我らの守りを破れるか。",
    "その勇気、いつまで続く。",
    "ここを通るなら、力を示せ。",
    "挑戦を後悔させてやろう。",
    "我らは決して退かぬ。",
    "次の一歩は踏ませない。",
    "お前の技、見せてもらおう。",
    "その刃に、我らは屈しない。",
    "勝利を望むなら、越えてみよ。",
    "まだ試練は始まったばかりだ。",
    "我らの力を甘く見るな。",
    "この場で己の限界を知れ。",
    "最後まで立っていられるか。",
    "我らの誇りを懸けて戦う。",
    "その決意、本物か確かめよう。",
    "この守りを越えてみせろ。",
    "勝つつもりなら、全力で来い。",
    "ここから先は一歩も譲らぬ。",
    "お前の力、認めさせてみろ。",
    "我らの刃が道を閉ざす。",
    "この試練に耐えてみせよ。",
    "お前の覚悟、最後まで貫け。",
    "我らを越える力を見せてみろ。",
    "決着をつける時が来た。",
    "その一歩に、すべてを懸けろ。",
    "我らの前で、己を証明せよ。",
    "最後の守りを破れるものか。",
    "ここを越えれば、道が開ける。",
    "さあ、最後の試練を始めよう。",
)


def clamp(value, low, high):
    return max(low, min(high, value))


class Player:
    def __init__(self):
        self.pos = pygame.Vector2(WIDTH / 2, GROUND_Y)
        self.facing = pygame.Vector2(1, 0)
        self.health = 1000
        self.max_health = 1000
        self.armor = 500
        self.max_armor = 500
        self.yen = 0
        self.owned = {0}
        self.weapon = 0

        self.jump_height = 0
        self.jump_velocity = 0
        self.slide_timer = 0
        self.slide_cooldown = 0
        self.attack_cooldown = 0
        self.attack_timer = 0
        self.invulnerable = 0
        self.moving = False
        self.armor_break_speech_timer = 0
        self.armor_break_sound_pending = False
        self.damage_grunt_pending = False
        self.kills = 0
        self.wounds = 0
        self.bleed_timer = 0
        self.body_support = None

    def take_damage(self, amount):
        if self.invulnerable <= 0 and self.jump_height < 15:
            previous_health = self.health
            previous_armor = self.armor
            had_armor = self.armor > 0
            absorbed = min(self.armor, amount)
            self.armor -= absorbed
            if had_armor and self.armor == 0:
                self.health = 100
                self.armor_break_speech_timer = 5.0
                self.armor_break_sound_pending = True
            else:
                self.health = max(0, self.health - (amount - absorbed))
            self.invulnerable = 0.65
            if self.health < previous_health or self.armor < previous_armor:
                self.damage_grunt_pending = True
                self.wounds = min(6, self.wounds + 1)

    def attack(self, enemies, blood_particles=None, armor_shards=None,
               target_pos=None):
        if self.attack_cooldown > 0:
            return False

        if target_pos is not None:
            target_pos = pygame.Vector2(target_pos)
            attack_origin = pygame.Vector2(
                self.pos.x,
                self.pos.y - self.jump_height - ACTOR_CLICK_OFFSET_Y)
            if attack_origin.distance_to(target_pos) > MOUSE_ATTACK_RADIUS:
                return False
            target_pos.y += self.jump_height

        self.attack_cooldown = 0.38
        self.attack_timer = 0.16
        weapon = WEAPONS[self.weapon]
        attack_range = weapon["range"]
        hit_any = False
        if target_pos is not None:
            aim_x = target_pos.x - self.pos.x
            if aim_x:
                self.facing = pygame.Vector2(1 if aim_x > 0 else -1, 0)

        # Hit enemies in front of the player and within weapon range.
        for enemy in enemies[:]:
            if enemy.health <= 0:
                continue
            enemy_target_pos = pygame.Vector2(
                enemy.pos.x, enemy.pos.y - ACTOR_CLICK_OFFSET_Y)
            if (target_pos is not None
                    and enemy_target_pos.distance_to(target_pos)
                    > MOUSE_ATTACK_RADIUS):
                continue
            offset = enemy.pos - self.pos
            distance = offset.length()

            if distance <= attack_range and distance > 0:
                direction = offset.normalize()
                if self.facing.dot(direction) > -0.15:
                    head_neck_hit = (
                        abs(offset.x) <= 43 and abs(offset.y) <= 18
                        and offset.x * self.facing.x >= 0
                    )
                    damage = enemy.health if head_neck_hit else weapon["damage"]
                    enemy.health -= damage
                    enemy.flash = 0.12
                    enemy.wounds = min(6, enemy.wounds + 1)
                    enemy.bleed_timer = 0
                    enemy.pain_timer = 0.9
                    hit_any = True
                    if blood_particles is not None:
                        spawn_blood(blood_particles, enemy.pos)
                    if head_neck_hit and armor_shards is not None:
                        spawn_armor_shard(armor_shards, enemy.pos)

                    # Fire Katana also deals a small burn hit.
                    if self.weapon == 4 and not head_neck_hit:
                        enemy.health -= 8

                    if enemy.health <= 0:
                        self.yen += enemy.reward
                        self.kills += 1
                        enemy.critical_hit = head_neck_hit
        return hit_any

    def update(self, keys, dt, enemies, corpses=()):
        self.attack_cooldown = max(0, self.attack_cooldown - dt)
        self.attack_timer = max(0, self.attack_timer - dt)
        self.armor_break_speech_timer = max(
            0, self.armor_break_speech_timer - dt)
        self.slide_cooldown = max(0, self.slide_cooldown - dt)
        self.invulnerable = max(0, self.invulnerable - dt)
        self.slide_timer = max(0, self.slide_timer - dt)
        self.bleed_timer = max(0, self.bleed_timer - dt)

        move = pygame.Vector2(0, 0)
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move.x -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move.x += 1

        self.moving = move.length_squared() > 0
        if move.length_squared() > 0:
            move = move.normalize()
            self.facing = move

            speed = 235
            if self.slide_timer > 0:
                speed = 650
            self.pos += move * speed * dt

        self.pos.x = clamp(self.pos.x, 35, WIDTH - 35)
        self.pos.y = GROUND_Y

        # A defeated enemy can act as a platform when the player lands on it.
        if self.body_support is not None:
            still_supported = (
                self.body_support in corpses
                and abs(self.pos.x - self.body_support["pos"].x)
                <= self.body_support["width"] / 2 + 8
            )
            if still_supported:
                self.jump_height = self.body_support["height"]
                self.jump_velocity = 0
            else:
                self.body_support = None

        # Jump physics
        if self.body_support is None and (
                self.jump_height > 0 or self.jump_velocity > 0):
            previous_height = self.jump_height
            self.jump_height += self.jump_velocity * dt
            self.jump_velocity -= 900 * dt
            if self.jump_velocity <= 0:
                crossed_bodies = [
                    body for body in corpses
                    if abs(self.pos.x - body["pos"].x)
                    <= body["width"] / 2 + 8
                    and previous_height >= body["height"] >= self.jump_height
                ]
                landing_body = max(
                    crossed_bodies,
                    key=lambda body: body["height"],
                    default=None,
                )
                if landing_body is not None:
                    self.jump_height = landing_body["height"]
                    self.jump_velocity = 0
                    self.body_support = landing_body
            if self.jump_height <= 0:
                self.jump_height = 0
                self.jump_velocity = 0

        # Enemies can hurt the player by touching them.
        for enemy in enemies:
            if self.pos.distance_to(enemy.pos) < 32:
                self.take_damage(10)

    def jump(self):
        if self.jump_height == 0 or self.body_support is not None:
            self.body_support = None
            self.jump_velocity = 390

    def slide(self):
        if self.slide_cooldown <= 0:
            self.slide_timer = 0.24
            self.slide_cooldown = 0.9
            self.invulnerable = max(self.invulnerable, 0.25)


class Enemy:
    TYPES = {
        "jumper":   {"health": 100, "speed": 105, "reward": 80,  "color": (170, 110, 235)},
        "slider":   {"health": 100, "speed": 85,  "reward": 100, "color": (80, 190, 210)},
        "swordsman":{"health": 100, "speed": 75,  "reward": 140, "color": (220, 95, 95)},
    }

    def __init__(self, kind, pos):
        stats = self.TYPES[kind]
        self.kind = kind
        self.pos = pygame.Vector2(pos)
        self.health = stats["health"]
        self.max_health = stats["health"]
        self.speed = stats["speed"]
        self.difficulty_scale = 1.0
        self.damage_scale = 1.0
        self.reward = stats["reward"]
        self.color = stats["color"]

        self.attack_cooldown = random.uniform(0.3, 1.0)
        self.attack_timer = 0
        self.facing = pygame.Vector2(-1, 0)
        self.moving = False
        self.action_timer = 0
        self.action_cooldown = random.uniform(0.5, 1.2)
        self.dash_direction = pygame.Vector2(0, 0)
        self.flash = 0
        self.whisper_timer = 0
        self.whisper_text = ""
        self.wounds = 0
        self.bleed_timer = 0
        self.pain_timer = 0
        self.critical_hit = False
        self.frightened = False

    def update(self, player, dt):
        self.attack_cooldown = max(0, self.attack_cooldown - dt)
        self.attack_timer = max(0, self.attack_timer - dt)
        self.action_cooldown = max(0, self.action_cooldown - dt)
        self.flash = max(0, self.flash - dt)
        self.pain_timer = max(0, self.pain_timer - dt)
        self.whisper_timer = max(0, self.whisper_timer - dt)
        self.bleed_timer = max(0, self.bleed_timer - dt)

        offset = player.pos - self.pos
        distance = max(1, offset.length())
        direction = offset / distance
        self.facing = direction
        self.moving = False

        if distance <= 64 and self.attack_cooldown <= 0:
            self.attack_timer = 0.2
            self.attack_cooldown = 1.15
            damage = 16 if self.kind == "swordsman" else 10
            player.take_damage(int(damage * self.damage_scale))
        elif self.kind == "jumper":
            if self.action_timer > 0:
                self.pos += self.dash_direction * 250 * self.difficulty_scale * dt
                self.action_timer -= dt
                self.moving = True
            elif self.action_cooldown <= 0 and distance < 320:
                self.dash_direction = direction
                self.action_timer = 0.42
                self.action_cooldown = 1.4
            else:
                self.pos += direction * self.speed * dt
                self.moving = True

        elif self.kind == "slider":
            if self.action_timer > 0:
                self.pos += self.dash_direction * 330 * self.difficulty_scale * dt
                self.action_timer -= dt
                self.moving = True
            elif self.action_cooldown <= 0 and distance < 370:
                self.dash_direction = direction
                self.action_timer = 0.30
                self.action_cooldown = 1.55
            else:
                self.pos += direction * self.speed * dt
                self.moving = True

        else:
            if distance > 64:
                self.pos += direction * self.speed * dt
                self.moving = True

        self.pos.x = clamp(self.pos.x, 20, WIDTH - 20)
        self.pos.y = clamp(self.pos.y, 115, GROUND_Y)


def draw_stickman(surface, pos, color, facing, weapon_name="", jumping=0,
                  sliding=False, is_enemy=False, flash=0, moving=False,
                  attacking=False, hurt=False):
    x, ground = int(pos.x), int(pos.y)
    y = int(ground - jumping)
    direction = 1 if facing.x >= 0 else -1

    if flash > 0:
        color = WHITE

    # Soft, modern shadow.
    pygame.draw.ellipse(surface, (12, 14, 22), (x - 20, ground - 6, 40, 12))
    pygame.draw.ellipse(surface, (30, 32, 42), (x - 14, ground - 4, 28, 7))

    # Sliding/dash pose.
    if sliding and not is_enemy:
        for offset in (8, 16, 24):
            trail_x = x - direction * offset
            pygame.draw.line(surface, (255, 255, 255),
                             (trail_x - 12 * direction, y - 18),
                             (trail_x + 12 * direction, y - 18), 2)
        pygame.draw.circle(surface, color, (x + 5, y - 15), 9, 3)
        pygame.draw.line(surface, color, (x - 20, y - 10), (x + 10, y - 7), 4)
        pygame.draw.line(surface, color, (x - 7, y - 8), (x - 24, y + 1), 4)
        pygame.draw.line(surface, color, (x + 2, y - 7), (x + 27, y - 1), 4)
        if not is_enemy:
            draw_samurai_armor(surface, x, y, direction)
        return

    # Head and torso.
    pygame.draw.circle(surface, color, (x, y - 52), 11, 3)
    pygame.draw.line(surface, color, (x, y - 41), (x, y - 8), 5)

    if moving and jumping == 0:
        step = 5 if (pygame.time.get_ticks() // 110) % 2 == 0 else -5
    else:
        step = 0

    # Arms, walking swing, or a raised two-arm sword strike.
    if hurt and is_enemy:
        pygame.draw.line(surface, color, (x, y - 34),
                         (x - 19, y - 44), 4)
        pygame.draw.line(surface, color, (x, y - 34),
                         (x + 18, y - 43), 4)
    elif attacking:
        pygame.draw.line(surface, color, (x, y - 34),
                         (x - 5 * direction, y - 58), 4)
        pygame.draw.line(surface, color, (x, y - 34),
                         (x + 20 * direction, y - 50), 4)
    else:
        arm_swing = step
        pygame.draw.line(surface, color, (x, y - 34),
                         (x - 18 + arm_swing * direction, y - 23), 4)
        pygame.draw.line(surface, color, (x, y - 34),
                         (x + 18 - arm_swing * direction, y - 23), 4)

    # Legs with an alternating walking or airborne pose.
    if jumping > 0:
        left_leg = (x - 21, y + 7)
        right_leg = (x + 18, y - 2)
    elif moving:
        left_leg = (x - 17 - step * direction, y + 5)
        right_leg = (x + 17 + step * direction, y + 5)
    else:
        left_leg = (x - 17, y + 5)
        right_leg = (x + 17, y + 5)
    pygame.draw.line(surface, color, (x, y - 10), left_leg, 4)
    pygame.draw.line(surface, color, (x, y - 10), right_leg, 4)

    if not is_enemy:
        draw_samurai_armor(surface, x, y, direction)

    # Draw the equipped weapon when using its in-world player pose.
    if weapon_name:
        sword_color = (100, 185, 255) if is_enemy else RED
        if attacking:
            hand_x = x + 20 * direction
            hand_y = y - 50
            blade_end_x = hand_x + 30 * direction
            blade_end_y = hand_y - 8
        else:
            hand_x = x + 18 * direction
            hand_y = y - 23
            blade_end_x = hand_x + 30 * direction
            blade_end_y = hand_y - 4
        handle_end = (hand_x + 6 * direction, hand_y)
        pygame.draw.line(surface, sword_color, (hand_x, hand_y),
                         (blade_end_x, blade_end_y), 3)
        pygame.draw.line(surface, (145, 148, 157), (hand_x, hand_y),
                         handle_end, 5)
        pygame.draw.line(surface, (205, 178, 112),
                         (hand_x + 6 * direction, hand_y - 3),
                         (hand_x + 6 * direction, hand_y + 3), 2)
        pygame.draw.line(surface, (90, 93, 103),
                         (hand_x + 2 * direction, hand_y - 2),
                         (hand_x + 4 * direction, hand_y + 2), 1)
        if weapon_name == "Martial Arts":
            pygame.draw.circle(surface, sword_color, (hand_x, hand_y), 5, 2)


def draw_samurai_armor(surface, x, y, direction):
    lacquer = (35, 76, 132)
    lacquer_light = (74, 139, 211)
    dark = (24, 35, 55)
    gold = (236, 177, 75)
    ivory = (235, 220, 184)

    # Kabuto: flared bowl, cheek guards, and the iconic crescent maedate.
    pygame.draw.polygon(surface, dark, [
        (x - 15, y - 55), (x - 13, y - 68), (x - 7, y - 75),
        (x + 7, y - 75), (x + 13, y - 68), (x + 15, y - 55),
        (x + 10, y - 51), (x - 10, y - 51),
    ])
    pygame.draw.arc(surface, gold, (x - 14, y - 70, 28, 22), 0.1, 3.05, 2)
    pygame.draw.line(surface, gold, (x - 16, y - 55), (x + 16, y - 55), 3)
    pygame.draw.polygon(surface, lacquer_light, [
        (x + direction * 2, y - 71),
        (x + direction * 8, y - 83),
        (x + direction * 5, y - 74),
        (x + direction * 17, y - 77),
        (x + direction * 6, y - 69),
    ])
    pygame.draw.line(surface, gold, (x + direction * 4, y - 72),
                     (x + direction * 13, y - 77), 2)

    # Menpo face guard with flared cheek plates and a bright eye slit.
    pygame.draw.polygon(surface, lacquer, [
        (x - 9, y - 53), (x + 9, y - 53), (x + 8, y - 44),
        (x + 3, y - 41), (x, y - 44), (x - 5, y - 41),
        (x - 8, y - 45),
    ])
    pygame.draw.line(surface, gold, (x - 8, y - 53), (x + 8, y - 53), 2)
    pygame.draw.line(surface, ivory, (x + direction * 2, y - 50),
                     (x + direction * 7, y - 50), 2)
    pygame.draw.line(surface, gold, (x, y - 44), (x, y - 41), 2)

    # Broad, layered sode shoulder guards.
    for side in (-1, 1):
        cx = x + side * 17
        pygame.draw.polygon(surface, dark, [
            (cx - 8, y - 39), (cx + 6, y - 39), (cx + 10, y - 34),
            (cx + 7, y - 25), (cx - 6, y - 24), (cx - 10, y - 31),
        ])
        pygame.draw.polygon(surface, lacquer, [
            (cx - 6, y - 37), (cx + 5, y - 37), (cx + 7, y - 33),
            (cx + 5, y - 27), (cx - 5, y - 27), (cx - 7, y - 32),
        ])
        for plate_y in (y - 35, y - 31, y - 27):
            pygame.draw.line(surface, gold, (cx - 5, plate_y),
                             (cx + 5, plate_y), 1)

    # Do-maru cuirass with raised trim and horizontal lamellar lacing.
    pygame.draw.polygon(surface, dark, [
        (x - 11, y - 42), (x + 11, y - 42), (x + 13, y - 35),
        (x + 10, y - 18), (x - 10, y - 18), (x - 13, y - 35),
    ])
    pygame.draw.polygon(surface, lacquer, [
        (x - 9, y - 40), (x + 9, y - 40), (x + 10, y - 34),
        (x + 8, y - 20), (x - 8, y - 20), (x - 10, y - 34),
    ])
    pygame.draw.line(surface, gold, (x - 8, y - 38), (x + 8, y - 38), 2)
    for plate_y in (y - 34, y - 30, y - 26, y - 22):
        pygame.draw.line(surface, lacquer_light, (x - 7, plate_y),
                         (x + 7, plate_y), 2)
        pygame.draw.circle(surface, gold, (x, plate_y), 1)

    # Armored kote bracers and rectangular kusazuri skirt panels.
    for side in (-1, 1):
        pygame.draw.line(surface, dark, (x + side * 14, y - 25),
                         (x + side * 19, y - 20), 7)
        pygame.draw.line(surface, lacquer, (x + side * 14, y - 25),
                         (x + side * 19, y - 20), 4)
        pygame.draw.line(surface, gold, (x + side * 15, y - 24),
                         (x + side * 18, y - 21), 1)

    pygame.draw.line(surface, gold, (x - 11, y - 17), (x + 11, y - 17), 3)
    for panel_x in (x - 8, x, x + 8):
        pygame.draw.polygon(surface, dark, [
            (panel_x - 4, y - 16), (panel_x + 4, y - 16),
            (panel_x + 5, y - 5), (panel_x, y - 1),
            (panel_x - 5, y - 5),
        ])
        pygame.draw.polygon(surface, lacquer, [
            (panel_x - 3, y - 15), (panel_x + 3, y - 15),
            (panel_x + 4, y - 6), (panel_x, y - 3),
            (panel_x - 4, y - 6),
        ])
        pygame.draw.line(surface, gold, (panel_x - 2, y - 12),
                         (panel_x + 2, y - 12), 1)

    # Suneate shin guards add armor all the way to the feet.
    for side in (-1, 1):
        shin_x = x + side * 12
        pygame.draw.line(surface, dark, (shin_x, y - 1),
                         (shin_x + side * 3, y + 5), 6)
        pygame.draw.line(surface, lacquer_light, (shin_x, y - 1),
                         (shin_x + side * 3, y + 5), 2)
        pygame.draw.circle(surface, gold,
                           (shin_x + side, y + 1), 1)


def draw_attack_effect(surface, player):
    if player.attack_timer <= 0:
        return

    weapon = WEAPONS[player.weapon]
    reach = int(weapon["range"] * 0.75)
    draw_sword_slash(surface, player.pos, player.facing, reach,
                     player.jump_height)


def draw_enemy_attack_effect(surface, enemy):
    if enemy.attack_timer > 0:
        draw_sword_slash(surface, enemy.pos, enemy.facing, 68)


def draw_sword_slash(surface, pos, facing, reach, vertical_offset=0):
    direction = 1 if facing.x >= 0 else -1
    x = int(pos.x)
    y = int(pos.y - vertical_offset)
    start = (x + 16 * direction, y - 30)
    end = (x + reach * direction, y - 38)
    pygame.draw.line(surface, (255, 255, 255), start, end, 4)
    pygame.draw.line(surface, (255, 255, 255),
                     (x + 24 * direction, y - 22),
                     (x + (reach - 12) * direction, y - 48), 2)

    arc_width = max(48, reach)
    arc_rect = pygame.Rect(
        x - arc_width // 2 if direction < 0 else x - 10,
        y - 82,
        arc_width,
        72,
    )
    if direction > 0:
        pygame.draw.arc(surface, (255, 255, 255), arc_rect, 1.2, 2.7, 3)
    else:
        pygame.draw.arc(surface, (255, 255, 255), arc_rect, 0.4, 1.9, 3)

    for radius in (4, 7, 10):
        pygame.draw.circle(surface, (255, 255, 255),
                           (end[0], end[1]), radius, 1)


def draw_health_bar(surface, pos, health, max_health, width=52):
    x = int(pos.x)
    y = int(pos.y) - 82
    ratio = clamp(health / max_health, 0, 1)
    pygame.draw.rect(surface, (35, 35, 45), (x - width // 2, y, width, 7))
    pygame.draw.rect(surface, RED,
                     (x - width // 2, y, int(width * ratio), 7))


def spawn_blood(particles, pos, count=7):
    origin = pygame.Vector2(pos.x, pos.y - 34)
    for _ in range(count):
        angle = random.uniform(0, math.tau)
        speed = random.uniform(35, 115)
        velocity = pygame.Vector2(math.cos(angle), math.sin(angle)) * speed
        particles.append({
            "pos": origin.copy(),
            "velocity": velocity,
            "life": random.uniform(0.22, 0.42),
            "max_life": 0.42,
            "radius": random.randint(2, 4),
            "color": random.choice(((190, 35, 48), (135, 24, 39),
                                    (225, 58, 65))),
        })


def update_blood(particles, dt):
    for particle in particles[:]:
        particle["life"] -= dt
        if particle["life"] <= 0:
            particles.remove(particle)
            continue
        particle["velocity"].y += 220 * dt
        particle["pos"] += particle["velocity"] * dt


def draw_blood(surface, particles):
    for particle in particles:
        fade = particle["life"] / particle["max_life"]
        radius = max(1, int(particle["radius"] * fade))
        pygame.draw.circle(surface, particle["color"],
                           (int(particle["pos"].x), int(particle["pos"].y)),
                           radius)


def spawn_armor_shard(shards, pos):
    shards.append({
        "pos": pygame.Vector2(pos.x, pos.y - 58),
        "velocity": pygame.Vector2(random.uniform(-95, 95),
                                   random.uniform(-190, -105)),
        "rotation": random.uniform(-0.7, 0.7),
        "spin": random.uniform(-8, 8),
        "life": 1.8,
    })


def update_armor_shards(shards, dt):
    for shard in shards[:]:
        shard["life"] -= dt
        if shard["life"] <= 0:
            shards.remove(shard)
            continue
        shard["velocity"].y += 500 * dt
        shard["pos"] += shard["velocity"] * dt
        shard["rotation"] += shard["spin"] * dt
        if shard["pos"].y >= GROUND_Y - 2:
            shard["pos"].y = GROUND_Y - 2
            shard["velocity"].y *= -0.3
            shard["velocity"].x *= 0.72
            shard["spin"] *= -0.45


def draw_armor_shards(surface, shards):
    for shard in shards:
        center = shard["pos"]
        angle = shard["rotation"]
        points = []
        for offset_x, offset_y in ((-7, -4), (7, -2), (2, 6)):
            rotated_x = offset_x * math.cos(angle) - offset_y * math.sin(angle)
            rotated_y = offset_x * math.sin(angle) + offset_y * math.cos(angle)
            points.append((int(center.x + rotated_x),
                           int(center.y + rotated_y)))
        pygame.draw.polygon(surface, (74, 139, 211), points)
        pygame.draw.polygon(surface, (205, 220, 237), points, 1)


def draw_wounds(surface, pos, count, vertical_offset=0):
    x = int(pos.x)
    y = int(pos.y - vertical_offset)
    for index in range(min(count, 6)):
        mark_x = x - 8 + (index % 3) * 7
        mark_y = y - 37 + (index // 3) * 8
        pygame.draw.line(surface, (112, 24, 39),
                         (mark_x - 2, mark_y - 2),
                         (mark_x + 2, mark_y + 2), 2)
        pygame.draw.line(surface, (224, 55, 66),
                         (mark_x - 1, mark_y - 2),
                         (mark_x + 3, mark_y + 2), 1)


def create_corpse(enemy, corpses=()):
    body_width = 48
    pile_slots = (
        (0, 0), (0, -24), (0, 24), (0, -48), (0, 48),
        (1, 0), (1, -24), (1, 24),
        (2, 0),
    )
    pile_counts = {}
    for body in corpses:
        center = body.get("pile_center")
        if center is not None:
            pile_counts[center] = pile_counts.get(center, 0) + 1

    nearby_piles = [
        center for center, count in pile_counts.items()
        if count < len(pile_slots) and abs(enemy.pos.x - center) <= 96
    ]
    if nearby_piles:
        pile_center = min(nearby_piles, key=lambda center: abs(enemy.pos.x - center))
    else:
        min_center = body_width * 1.5
        max_center = WIDTH - min_center
        candidates = [
            min_center + index * 24
            for index in range(int((max_center - min_center) // 24) + 1)
        ]
        available_centers = [
            center for center in candidates
            if all(abs(center - existing) >= 144 for existing in pile_counts)
        ]
        if available_centers:
            pile_center = min(
                available_centers,
                key=lambda center: abs(enemy.pos.x - center),
            )
        else:
            pile_center = clamp(enemy.pos.x, min_center, max_center)

    pile_index = pile_counts.get(pile_center, 0)
    if pile_index < len(pile_slots):
        layer, offset_x = pile_slots[pile_index]
        stack_height = layer * 18
    else:
        layer = pile_index - len(pile_slots) + 3
        offset_x = 0
        stack_height = layer * 18
    return {
        "pos": pygame.Vector2(pile_center + offset_x, GROUND_Y - stack_height),
        "facing": enemy.facing.copy(),
        "wounds": max(1, enemy.wounds),
        "critical_hit": enemy.critical_hit,
        "width": body_width,
        "height": stack_height + 18,
        "pile_center": pile_center,
    }


def draw_corpse(surface, body):
    x = int(body["pos"].x)
    y = int(body["pos"].y)
    facing = 1 if body["facing"].x >= 0 else -1
    corpse_color = (164, 169, 180)
    dark = (55, 59, 70)

    pygame.draw.ellipse(surface, (17, 18, 26), (x - 27, y - 5, 54, 11))
    pygame.draw.line(surface, dark, (x - 16, y - 12), (x + 12, y - 8), 11)
    pygame.draw.line(surface, corpse_color,
                     (x - 16, y - 13), (x + 12, y - 9), 7)
    pygame.draw.circle(surface, dark, (x + 19 * facing, y - 10), 9)
    pygame.draw.circle(surface, corpse_color, (x + 19 * facing, y - 11), 7)
    pygame.draw.line(surface, corpse_color, (x - 3, y - 10),
                     (x - 21, y - 1), 4)
    pygame.draw.line(surface, corpse_color, (x + 3, y - 10),
                     (x + 22, y - 2), 4)
    pygame.draw.line(surface, dark, (x - 10, y - 8),
                     (x - 22, y - 1), 6)
    pygame.draw.line(surface, dark, (x + 3, y - 8),
                     (x + 15, y - 1), 6)
    if body.get("critical_hit"):
        # A knocked-off helmet marks a critical hit; the body remains intact.
        pygame.draw.polygon(surface, (35, 76, 132), [
            (x + 20 * facing - 7, y - 23),
            (x + 20 * facing + 7, y - 22),
            (x + 20 * facing + 4, y - 16),
            (x + 20 * facing - 5, y - 16),
        ])
        pygame.draw.line(surface, (236, 177, 75),
                         (x + 20 * facing - 5, y - 20),
                         (x + 20 * facing + 5, y - 20), 1)

    # A couple of restrained red marks keep the fallen body readable.
    for index in range(min(body["wounds"], 3)):
        mark_x = x - 5 + index * 6
        pygame.draw.line(surface, (175, 35, 48),
                         (mark_x - 2, y - 14), (mark_x + 2, y - 9), 2)
    pygame.draw.ellipse(surface, (105, 25, 38), (x - 25, y - 3, 13, 4))


def draw_player_health_bar(surface, pos, health, max_health=1000, jumping=0):
    width = 92
    x = int(pos.x)
    y = int(pos.y - jumping) - 88
    ratio = clamp(health / max_health, 0, 1)

    pygame.draw.rect(surface, (18, 20, 28),
                     (x - width // 2 - 2, y - 2, width + 4, 11),
                     border_radius=6)
    pygame.draw.rect(surface, (55, 58, 69),
                     (x - width // 2, y, width, 7),
                     border_radius=4)
    if ratio > 0:
        bar_color = RED if ratio < 0.35 else ORANGE
        pygame.draw.rect(surface, bar_color,
                         (x - width // 2, y, int(width * ratio), 7),
                         border_radius=4)


def draw_text(surface, text, font, color, center):
    image = font.render(text, True, color)
    rect = image.get_rect(center=center)
    surface.blit(image, rect)


def spawn_enemy(enemies, level):
    kind = random.choice(["jumper", "slider", "swordsman"])
    if random.random() < 0.5:
        x = random.choice([20, WIDTH - 20])
    else:
        x = random.uniform(25, WIDTH - 25)
    enemy = Enemy(kind, (x, GROUND_Y))
    enemy.difficulty_scale = 1 + (level - 1) * 0.018
    enemy.damage_scale = 1 + (level - 1) * 0.012
    enemy.speed *= enemy.difficulty_scale
    enemy.attack_cooldown /= enemy.difficulty_scale
    enemy.action_cooldown /= enemy.difficulty_scale
    enemies.append(enemy)


def draw_anime_background(surface):
    # Layered sunset sky inspired by an anime sky.
    sky_bands = [
        (18, 24, 46),
        (34, 38, 74),
        (72, 54, 94),
        (131, 82, 105),
    ]
    band_height = GROUND_Y // len(sky_bands)
    for index, color in enumerate(sky_bands):
        pygame.draw.rect(surface, color,
                         (0, index * band_height, WIDTH, band_height + 1))

    # Large glowing sun and soft rings.
    sun_x, sun_y = 770, 185
    for radius, alpha_color in (
        (82, (250, 174, 147)),
        (62, (255, 202, 153)),
        (42, (255, 224, 170)),
    ):
        pygame.draw.circle(surface, alpha_color, (sun_x, sun_y), radius)

    # Wispy anime clouds.
    cloud_color = (244, 218, 218)
    for cx, cy, scale in ((145, 145, 1.0), (430, 105, 0.75), (650, 230, 0.55)):
        pygame.draw.ellipse(surface, cloud_color,
                            (cx - 55 * scale, cy - 10 * scale,
                             120 * scale, 24 * scale))
        pygame.draw.ellipse(surface, cloud_color,
                            (cx - 25 * scale, cy - 22 * scale,
                             70 * scale, 42 * scale))

    # Distant mountain silhouettes.
    pygame.draw.polygon(surface, (52, 49, 82),
                        [(0, 410), (90, 285), (175, 405), (300, 250),
                         (430, 405), (555, 270), (700, 405),
                         (815, 300), (960, 410)])
    pygame.draw.polygon(surface, (35, 38, 66),
                        [(0, 435), (125, 330), (250, 435), (390, 320),
                         (530, 435), (680, 325), (820, 435),
                         (960, 350), (960, 525), (0, 525)])

    # Sloped fields and a far temple pagoda.
    pygame.draw.ellipse(surface, (42, 62, 70), (-120, 430, 700, 180))
    pygame.draw.ellipse(surface, (48, 72, 76), (520, 420, 560, 175))

    pagoda_x, pagoda_y = 570, 355
    pygame.draw.rect(surface, (43, 39, 55),
                     (pagoda_x - 8, pagoda_y + 12, 16, 108))
    for level in range(3):
        y = pagoda_y + level * 28
        width = 80 - level * 12
        pygame.draw.polygon(surface, (66, 48, 66),
                            [(pagoda_x - width // 2 - 10, y),
                             (pagoda_x + width // 2 + 10, y),
                             (pagoda_x + width // 2 - 4, y + 10),
                             (pagoda_x - width // 2 + 4, y + 10)])
        pygame.draw.rect(surface, (54, 42, 58),
                         (pagoda_x - width // 2 + 12, y + 10,
                          width - 24, 24))

    # Cherry-blossom branches along the arena edge.
    pygame.draw.line(surface, (67, 44, 55), (-20, 420), (175, 330), 18)
    pygame.draw.line(surface, (67, 44, 55), (180, 335), (245, 300), 8)
    pygame.draw.line(surface, (67, 44, 55), (980, 405), (820, 318), 16)

    for cx, cy in ((20, 390), (70, 365), (120, 345), (170, 330),
                   (850, 350), (900, 365), (945, 390)):
        for px in (-18, 0, 18):
            pygame.draw.circle(surface, (255, 171, 190),
                               (cx + px, cy + (px % 12)), 7)


def draw_shop(surface, player):
    panel = pygame.Rect(WIDTH // 2 - 390, 85, 780, 470)
    shadow = panel.move(0, 8)
    pygame.draw.rect(surface, (10, 12, 18), shadow, border_radius=18)
    pygame.draw.rect(surface, (35, 39, 52), panel, border_radius=18)
    pygame.draw.rect(surface, (255, 255, 255), panel, 2, border_radius=18)
    draw_text(surface, "WEAPON SHOP", BIG_FONT, GOLD,
              (WIDTH // 2, 125))
    draw_text(surface, f"Yen: {player.yen}", FONT, WHITE,
              (WIDTH // 2, 165))

    for index, weapon in enumerate(WEAPONS):
        y = 205 + index * 58
        rect = pygame.Rect(WIDTH // 2 - 330, y, 660, 48)
        color = (48, 52, 66)
        if player.weapon == index:
            color = (74, 57, 43)
        pygame.draw.rect(surface, color, rect, border_radius=10)
        pygame.draw.rect(surface, ORANGE if player.weapon == index else (95, 98, 112),
                         rect, 2, border_radius=10)

        label = f"{index + 1}. {weapon['name']}  -  {weapon['damage']} damage"
        status = "OWNED" if index in player.owned else f"{weapon['price']} yen"
        if player.weapon == index:
            status = "EQUIPPED"
        draw_text(surface, label, FONT, weapon["color"],
                  (WIDTH // 2 - 230, y + 24))
        draw_text(surface, status, SMALL_FONT, WHITE,
                  (WIDTH // 2 + 220, y + 24))

    draw_text(surface, "Press 1-5 to equip or buy, and B to return",
              SMALL_FONT, WHITE, (WIDTH // 2, 515))


def try_buy_or_equip(player, index):
    weapon = WEAPONS[index]
    if index in player.owned:
        player.weapon = index
        return
    if player.yen >= weapon["price"]:
        player.yen -= weapon["price"]
        player.owned.add(index)
        player.weapon = index


def enemy_count_for_level(level):
    return max(11, 4 + level // 2)


def reset_game(yen=0, owned=None, weapon=0):
    player = Player()
    player.yen = yen
    if owned is not None:
        player.owned = set(owned)
    if weapon in player.owned:
        player.weapon = weapon
    return player, [], 1, 0.8, enemy_count_for_level(1)


def draw_title_screen(surface):
    surface.fill((8, 10, 17))
    panel = pygame.Rect(130, 48, 700, 544)
    pygame.draw.rect(surface, (20, 24, 36), panel, border_radius=22)
    pygame.draw.rect(surface, ORANGE, panel, 2, border_radius=22)
    draw_text(surface, "SAMURAI STICKMAN", BIG_FONT, ORANGE,
              (WIDTH // 2, 102))
    draw_text(surface, "50 LEVELS  |  SURVIVE THE BLOSSOM ARENA",
              SMALL_FONT, WHITE, (WIDTH // 2, 145))

    instructions = [
        ("A / D or LEFT / RIGHT", "Move"),
        ("SPACE", "Jump"),
        ("W or UP ARROW", "Attack with your sword"),
        ("L", "Dash / slide"),
        ("P", "Pause / resume"),
        ("B", "Open / close weapon shop"),
        ("1 - 5", "Buy or equip weapons in the shop"),
        ("ESC", "Quit"),
    ]
    for index, (key, action) in enumerate(instructions):
        y = 198 + index * 39
        draw_text(surface, key, FONT, (255, 196, 128),
                  (WIDTH // 2 - 150, y))
        draw_text(surface, action, FONT, WHITE,
                  (WIDTH // 2 + 135, y))

    draw_text(surface, "Defeat every enemy to advance. Each level gets tougher.",
              SMALL_FONT, (190, 195, 207), (WIDTH // 2, 530))
    draw_text(surface, "PRESS ENTER TO START", FONT, (110, 255, 145),
              (WIDTH // 2, 566))


def main():
    audio_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio")
    armor_break_sound_path = os.path.join(audio_dir, "armor_break_jp.wav")
    level_clear_sound_path = os.path.join(audio_dir, "level_clear_jp.mp3")
    player_grunt_path = os.path.join(audio_dir, "player_grunt_jp.mp3")
    enemy_ouch_path = os.path.join(audio_dir, "enemy_ouch_en.mp3")
    enemy_frightened_path = os.path.join(
        audio_dir, "enemy_frightened_jp.mp3")
    enemy_level_sound_paths = [
        os.path.join(audio_dir, f"enemy_level_{level:02d}.mp3")
        for level in range(1, 51)
    ]
    required_audio_paths = [
        armor_break_sound_path,
        level_clear_sound_path,
        player_grunt_path,
        enemy_ouch_path,
        enemy_frightened_path,
        *enemy_level_sound_paths,
    ]
    missing_audio = [
        os.path.basename(path)
        for path in required_audio_paths
        if not os.path.isfile(path)
    ]
    if missing_audio:
        raise FileNotFoundError(
            "Missing Japanese voice audio in the game's audio folder: "
            + ", ".join(missing_audio)
        )

    armor_break_sound = pygame.mixer.Sound(armor_break_sound_path)
    level_clear_sound = pygame.mixer.Sound(level_clear_sound_path)
    player_grunt_sound = pygame.mixer.Sound(player_grunt_path)
    enemy_ouch_sound = pygame.mixer.Sound(enemy_ouch_path)
    enemy_frightened_sound = pygame.mixer.Sound(enemy_frightened_path)
    enemy_level_sounds = [
        pygame.mixer.Sound(path) for path in enemy_level_sound_paths
    ]

    voice_channel = pygame.mixer.Channel(0)
    grunt_channel = pygame.mixer.Channel(1)
    pain_channel = pygame.mixer.Channel(2)

    def play_voice(sound):
        voice_channel.set_volume(1.0)
        voice_channel.play(sound)

    def play_grunt(sound):
        if not grunt_channel.get_busy():
            grunt_channel.set_volume(0.9)
            grunt_channel.play(sound)

    def play_enemy_pain():
        pain_channel.set_volume(1.0)
        pain_channel.play(enemy_ouch_sound)

    def play_enemy_frightened():
        voice_channel.set_volume(0.9)
        voice_channel.play(enemy_frightened_sound)

    player, enemies, level, spawn_timer, enemies_to_spawn = reset_game()
    blood_particles = []
    armor_shards = []
    corpses = []
    level_enemy_total = enemies_to_spawn
    enemies_spawned = 0
    level_kills_start = player.kills
    level_whisper_played = False
    level_fear_triggered = False
    game_state = "title"
    paused = False
    shop_open = False
    transition_timer = 0
    next_level = 1
    running = True

    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.033)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif game_state == "title" and event.key in (
                        pygame.K_RETURN, pygame.K_KP_ENTER):
                    game_state = "playing"
                elif game_state in ("game_over", "victory") and event.key == pygame.K_r:
                    saved_yen = player.yen
                    saved_owned = player.owned.copy()
                    saved_weapon = player.weapon
                    player, enemies, level, spawn_timer, enemies_to_spawn = (
                        reset_game(saved_yen, saved_owned, saved_weapon))
                    level_enemy_total = enemies_to_spawn
                    enemies_spawned = 0
                    level_kills_start = player.kills
                    level_whisper_played = False
                    level_fear_triggered = False
                    blood_particles.clear()
                    armor_shards.clear()
                    corpses.clear()
                    game_state = "playing"
                    paused = False
                    shop_open = False
                elif game_state == "playing":
                    if event.key == pygame.K_p and not shop_open:
                        paused = not paused
                    elif event.key == pygame.K_b and player.health > 0 and not paused:
                        shop_open = not shop_open
                    elif not paused and not shop_open and event.key == pygame.K_SPACE:
                        player.jump()
                    elif (not paused and not shop_open
                          and event.key in (pygame.K_w, pygame.K_UP)):
                        if player.attack(enemies, blood_particles, armor_shards):
                            play_enemy_pain()
                    elif not paused and not shop_open and event.key == pygame.K_l:
                        player.slide()
                    elif shop_open and pygame.K_1 <= event.key <= pygame.K_5:
                        try_buy_or_equip(player, event.key - pygame.K_1)

            elif (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                  and game_state == "playing" and not paused and not shop_open
                  and player.health > 0):
                if player.attack(
                        enemies, blood_particles, armor_shards, event.pos):
                    play_enemy_pain()

        if game_state == "playing" and not paused and not shop_open:
            keys = pygame.key.get_pressed()
            player.update(keys, dt, enemies, corpses)
            if player.damage_grunt_pending:
                spawn_blood(blood_particles, player.pos)
            if player.armor_break_sound_pending:
                play_voice(armor_break_sound)
                player.armor_break_sound_pending = False
            if player.damage_grunt_pending:
                play_grunt(player_grunt_sound)
                player.damage_grunt_pending = False
            if player.wounds and player.bleed_timer <= 0:
                spawn_blood(
                    blood_particles,
                    pygame.Vector2(player.pos.x,
                                   player.pos.y - player.jump_height),
                    count=2,
                )
                player.bleed_timer = 0.35

            for enemy in enemies[:]:
                if enemy.health <= 0:
                    corpses.append(create_corpse(enemy, corpses))
                    enemies.remove(enemy)
                    continue

                enemy.update(player, dt)
                if player.damage_grunt_pending:
                    spawn_blood(blood_particles, player.pos)
                if player.armor_break_sound_pending:
                    play_voice(armor_break_sound)
                    player.armor_break_sound_pending = False
                if player.damage_grunt_pending:
                    play_grunt(player_grunt_sound)
                    player.damage_grunt_pending = False
                if enemy.wounds and enemy.bleed_timer <= 0:
                    spawn_blood(blood_particles, enemy.pos, count=2)
                    enemy.bleed_timer = 0.35
                if enemy.health <= 0:
                    corpses.append(create_corpse(enemy, corpses))
                    enemies.remove(enemy)

            level_kills = player.kills - level_kills_start
            if (not level_fear_triggered and level_enemy_total
                    and level_kills / level_enemy_total > 0.9):
                level_fear_triggered = True
                play_enemy_frightened()
                for enemy in enemies:
                    enemy.frightened = True
                    enemy.whisper_text = "怖い……逃げろ！"
                    enemy.whisper_timer = 4.0

            if player.health <= 0:
                game_state = "game_over"
            else:
                spawn_timer -= dt
                if enemies_to_spawn > 0 and spawn_timer <= 0:
                    spawn_enemy(enemies, level)
                    enemies_to_spawn -= 1
                    enemies_spawned += 1
                    spawn_timer = max(0.38, 1.05 - level * 0.012)
                    if level_fear_triggered:
                        enemies[-1].frightened = True
                        enemies[-1].whisper_text = "怖い……逃げろ！"
                        enemies[-1].whisper_timer = 4.0
                    midpoint = (level_enemy_total + 1) // 2
                    if (not level_fear_triggered and not level_whisper_played
                            and enemies_spawned >= midpoint and enemies):
                        whispering_enemy = random.choice(enemies)
                        whispering_enemy.whisper_text = (
                            LEVEL_ENEMY_LINES[level - 1])
                        whispering_enemy.whisper_timer = 4.0
                        voice_channel.set_volume(0.18)
                        voice_channel.play(enemy_level_sounds[level - 1])
                        level_whisper_played = True

                if enemies_to_spawn == 0 and not enemies:
                    voice_channel.stop()
                    pain_channel.stop()
                    if level >= 50:
                        game_state = "victory"
                    else:
                        next_level = level + 1
                        play_voice(level_clear_sound)
                        transition_timer = max(2.0, level_clear_sound.get_length())
                        game_state = "level_transition"

            update_blood(blood_particles, dt)
            update_armor_shards(armor_shards, dt)

        if game_state == "level_transition":
            transition_timer -= dt
            if transition_timer <= 0:
                level = next_level
                enemies_to_spawn = enemy_count_for_level(level)
                level_enemy_total = enemies_to_spawn
                enemies_spawned = 0
                level_kills_start = player.kills
                level_whisper_played = False
                level_fear_triggered = False
                spawn_timer = 0.8
                game_state = "playing"

        if game_state == "title":
            draw_title_screen(screen)
        elif game_state in ("game_over", "level_transition", "victory"):
            screen.fill((0, 0, 0))
            visible = (pygame.time.get_ticks() // 350) % 2 == 0
            if game_state == "game_over":
                if visible:
                    draw_text(screen, "GAME OVER", BIG_FONT, RED,
                              (WIDTH // 2, HEIGHT // 2 - 35))
                draw_text(screen, f"YEN: {player.yen}  |  PRESS R TO RESTART",
                          FONT, WHITE, (WIDTH // 2, HEIGHT // 2 + 30))
            elif game_state == "level_transition":
                draw_text(screen, "CONGRATS, YOU'VE FINISHED THIS LEVEL",
                          FONT, (100, 255, 130), (WIDTH // 2, HEIGHT // 2 - 35))
                draw_text(screen, "CAN YOU FINISH THE NEXT?",
                          FONT, (100, 255, 130), (WIDTH // 2, HEIGHT // 2 + 5))
                draw_text(screen, f"NEXT LEVEL: {next_level}",
                          SMALL_FONT, WHITE, (WIDTH // 2, HEIGHT // 2 + 48))
            elif visible:
                draw_text(screen, "YOU BEAT ALL 50 LEVELS!", BIG_FONT,
                          (100, 255, 130), (WIDTH // 2, HEIGHT // 2 - 25))
                draw_text(screen, "PRESS R TO PLAY AGAIN", FONT, WHITE,
                          (WIDTH // 2, HEIGHT // 2 + 35))
        else:
            screen.fill(BG)
            draw_anime_background(screen)

            # Falling petals add gentle movement to the anime scene.
            tick = pygame.time.get_ticks()
            for index in range(16):
                petal_x = (index * 79 + tick * (0.018 + (index % 3) * 0.004)) % WIDTH
                petal_y = (100 + index * 31 + tick * (0.035 + (index % 4) * 0.008)) % GROUND_Y
                pygame.draw.ellipse(screen, (255, 181, 198),
                                    (int(petal_x), int(petal_y), 7, 3))

            pygame.draw.rect(screen, GROUND,
                             (0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y))
            pygame.draw.line(screen, (95, 100, 116), (0, GROUND_Y),
                             (WIDTH, GROUND_Y), 2)
            pygame.draw.rect(screen, (31, 34, 44),
                             (0, GROUND_Y + 3, WIDTH, 4))

            for body in corpses:
                draw_corpse(screen, body)
            draw_armor_shards(screen, armor_shards)

            for enemy in enemies:
                enemy_draw_pos = enemy.pos
                if enemy.frightened:
                    tremble_phase = pygame.time.get_ticks() * 0.075 + enemy.pos.x
                    tremble = pygame.Vector2(
                        math.sin(tremble_phase) * 3,
                        math.cos(tremble_phase * 1.4) * 1.5,
                    )
                    enemy_draw_pos = enemy.pos + tremble

                draw_stickman(screen, enemy_draw_pos, WHITE, enemy.facing,
                              weapon_name="Enemy Sword", is_enemy=True,
                              flash=enemy.flash, moving=enemy.moving,
                              attacking=enemy.attack_timer > 0,
                              hurt=enemy.pain_timer > 0)
                draw_wounds(screen, enemy_draw_pos, enemy.wounds)
                draw_enemy_attack_effect(screen, enemy)
                draw_health_bar(screen, enemy_draw_pos, enemy.health,
                                enemy.max_health)
                if enemy.pain_timer > 0:
                    pain_label = SMALL_FONT.render("OUCH!", True, (38, 30, 35))
                    pain_rect = pain_label.get_rect(
                        center=(int(enemy_draw_pos.x),
                                int(enemy_draw_pos.y) - 102))
                    pain_rect.inflate_ip(18, 12)
                    pygame.draw.rect(screen, (255, 239, 230), pain_rect,
                                     border_radius=8)
                    pygame.draw.rect(screen, (184, 90, 82), pain_rect, 1,
                                     border_radius=8)
                    screen.blit(pain_label,
                                pain_label.get_rect(center=pain_rect.center))
                if enemy.whisper_timer > 0:
                    whisper_label = SMALL_FONT.render(
                        (f"（恐怖）{enemy.whisper_text}" if enemy.frightened
                         else f"（仲間に囁く）{enemy.whisper_text}"), True,
                        (35, 40, 54))
                    whisper_rect = whisper_label.get_rect(
                        center=(int(enemy_draw_pos.x),
                                int(enemy_draw_pos.y) - 105))
                    whisper_rect.inflate_ip(20, 12)
                    whisper_rect.clamp_ip(screen.get_rect())
                    pygame.draw.rect(screen, (230, 235, 248), whisper_rect,
                                     border_radius=9)
                    pygame.draw.rect(screen, (116, 145, 190), whisper_rect, 1,
                                     border_radius=9)
                    screen.blit(whisper_label,
                                whisper_label.get_rect(center=whisper_rect.center))

            draw_blood(screen, blood_particles)

            if player.health > 0:
                draw_stickman(screen, player.pos, ORANGE, player.facing,
                              WEAPONS[player.weapon]["name"],
                              jumping=int(player.jump_height),
                              sliding=player.slide_timer > 0,
                              moving=player.moving,
                              attacking=player.attack_timer > 0)
                draw_wounds(screen, player.pos, player.wounds,
                            vertical_offset=player.jump_height)
                draw_attack_effect(screen, player)
                draw_player_health_bar(screen, player.pos, player.health,
                                       player.max_health,
                                       jumping=int(player.jump_height))
                if player.armor_break_speech_timer > 0:
                    speech = "身の程を知れ、愚か者。"
                    bubble = SMALL_FONT.render(speech, True, (25, 30, 42))
                    bubble_rect = bubble.get_rect(
                        center=(int(player.pos.x),
                                int(player.pos.y - player.jump_height - 112)))
                    bubble_rect.inflate_ip(22, 14)
                    pygame.draw.rect(screen, (245, 246, 250), bubble_rect,
                                     border_radius=10)
                    pygame.draw.polygon(screen, (245, 246, 250), [
                        (int(player.pos.x) - 5, bubble_rect.bottom - 1),
                        (int(player.pos.x) + 6, bubble_rect.bottom - 1),
                        (int(player.pos.x), bubble_rect.bottom + 9),
                    ])
                    screen.blit(bubble, bubble.get_rect(center=bubble_rect.center))

            # Modern top HUD.
            pygame.draw.rect(screen, (28, 31, 42),
                             (18, 14, 470, 48), border_radius=12)
            pygame.draw.rect(screen, (46, 50, 64),
                             (18, 14, 470, 48), 1, border_radius=12)
            pygame.draw.circle(screen, RED, (42, 38), 8)
            draw_text(screen, f"HP {player.health}/{player.max_health}",
                      SMALL_FONT, WHITE, (105, 38))
            draw_text(screen, f"ARMOR {player.armor}/{player.max_armor}",
                      SMALL_FONT, (120, 210, 255), (245, 38))
            draw_text(screen, f"YEN {player.yen}", SMALL_FONT, GOLD, (355, 38))
            draw_text(screen, f"LV {level}", SMALL_FONT, ORANGE, (430, 38))

            pygame.draw.rect(screen, (28, 31, 42),
                             (WIDTH - 458, 14, 440, 48), border_radius=12)
            pygame.draw.rect(screen, (46, 50, 64),
                             (WIDTH - 458, 14, 440, 48), 1, border_radius=12)
            draw_text(screen, "A/D MOVE   SPACE JUMP   W/UP ATTACK   P PAUSE   B SHOP",
                      SMALL_FONT, (220, 220, 228), (WIDTH - 238, 38))

            if shop_open:
                draw_shop(screen, player)
            elif paused:
                pause_panel = pygame.Rect(WIDTH // 2 - 190, HEIGHT // 2 - 80,
                                          380, 160)
                pygame.draw.rect(screen, (24, 27, 38), pause_panel,
                                 border_radius=18)
                pygame.draw.rect(screen, ORANGE, pause_panel, 2,
                                 border_radius=18)
                draw_text(screen, "PAUSED", BIG_FONT, WHITE,
                          (WIDTH // 2, HEIGHT // 2 - 24))
                draw_text(screen, "Press P to resume", FONT, ORANGE,
                          (WIDTH // 2, HEIGHT // 2 + 28))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()