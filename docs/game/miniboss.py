import random
import pygame
from enemies import SuperMinion
from animator import Animator


class HomingOrb:
    """Bola de energia que persegue o jogador, mas se desfaz ao ser atravessada pelo dash."""

    def __init__(self, x, y, target_pos):
        self.pos = pygame.math.Vector2(x, y)
        self.rect = pygame.Rect(x - 12, y - 12, 24, 24)
        to_target = target_pos - self.pos
        self.vel = (
            to_target.normalize() * 285
            if to_target.length() > 0
            else pygame.math.Vector2(0, 285)
        )
        self.speed = 285
        self.turn_rate = 3.2
        self.lifetime = 4.5
        self.alive = True

    def update(self, dt, player):
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.alive = False
            return

        to_player = pygame.math.Vector2(
            player.rect.centerx - self.pos.x,
            player.rect.centery - self.pos.y,
        )
        if to_player.length() > 0:
            desired_vel = to_player.normalize() * self.speed
            self.vel = self.vel.lerp(desired_vel, min(1.0, self.turn_rate * dt))
            if self.vel.length() > 0:
                self.vel = self.vel.normalize() * self.speed

        self.pos += self.vel * dt
        self.rect.center = (round(self.pos.x), round(self.pos.y))

        if player.is_dashing and self.rect.inflate(18, 18).colliderect(player.rect):
            self.alive = False
            return

        if self.rect.colliderect(player.rect):
            if player.take_damage(1, self.rect.centerx):
                self.alive = False

    def draw(self, surface):
        pygame.draw.circle(surface, (180, 70, 255), self.rect.center, 13)
        pygame.draw.circle(surface, (245, 215, 255), self.rect.center, 6)


class GroundWave:
    """Ataque rasteiro na altura do chão para o jogador pular."""

    def __init__(self, x, floor_y, direction):
        self.w = 34
        self.h = 54
        self.rect = pygame.Rect(x, floor_y - self.h, self.w, self.h)
        self.pos_x = float(x)
        self.vel_x = direction * 470
        self.alive = True

    def update(self, dt, player):
        self.pos_x += self.vel_x * dt
        self.rect.x = round(self.pos_x)

        if self.rect.right < 40 or self.rect.left > 1240:
            self.alive = False
            return

        if self.rect.colliderect(player.rect):
            player.take_damage(1, self.rect.centerx)

    def draw(self, surface):
        pygame.draw.rect(surface, (255, 95, 55), self.rect, border_radius=5)
        inner = self.rect.inflate(-12, -10)
        pygame.draw.rect(surface, (255, 225, 140), inner, border_radius=3)


class IntermediateBoss(SuperMinion):
    """Boss Intermediário com 2 fases: Super Minion acelerado (F1) e Olho Alado (F2)."""

    def __init__(self, x, y):
        super().__init__(x, y)
        self.rect.size = (64, 84)
        self.rect.topleft = (x, y)
        self.pos = pygame.math.Vector2(x, y)

        self.max_hp = 200
        self.hp = self.max_hp
        self.phase = 1

        # Fase 1: Super Minion com velocidade aumentada
        self.chase_speed = 295
        self.lunge_speed = 890
        self.slash_windup_time = 0.45
        self.slash_active_time = 0.18
        self.lunge_windup_time = 0.32
        self.lunge_time = 0.22
        self.laser_track_time = 0.85
        self.laser_lock_time = 0.35
        self.laser_fire_time = 0.22
        self.recover_time = 0.35
        self.laser_cd = 2.0
        self.laser_cd_timer = 0.8

        # Fase 2: Voo + Ciclo de 4 ataques
        self.floor_y = 660
        self.sky_y = 160
        self.hover_dir = 1
        self.last_sky_attack = None

        self.temp_platforms = []
        self.floor_lasers = []
        self.lasers_firing = False
        self.atk1_wave = 0

        self.floor_fire_active = False
        self.floor_fire_rect = pygame.Rect(40, self.floor_y - 18, 1200, 18)

        self.ground_waves = []
        self.wave_spawn_count = 0
        self.wave_spawn_timer = 0.0
        self.pending_wave_side = None

        self.orbs = []
        self.orb_burst_count = 0
        self.orb_burst_timer = 0.0

        # Sprites do Boss fatiadas (assets/boss/)
        self.animator = Animator("assets/boss", scale=1.0, default_fps=12)
        self.animator.play("fly", loop=True)

    def get_temp_platforms(self):
        return self.temp_platforms

    def take_damage(self, amount, source_x):
        super().take_damage(amount, source_x)
        if self.phase == 1 and 0 < self.hp <= self.max_hp // 2:
            self._enter_phase_2()

    def _enter_phase_2(self):
        self.phase = 2
        self.knockback_force = 0
        self.knockback_timer = 0.0
        self.vel.update(0, 0)
        self.slash_rect = pygame.Rect(0, 0, 0, 0)
        self.rect.size = (92, 68)
        self.state = "P2_TRANSITION"
        self.state_timer = 0.85

    def _start_next_sky_attack(self):
        choices = [1, 3, 4]
        if self.last_sky_attack in choices:
            choices.remove(self.last_sky_attack)
        atk = random.choice(choices)
        self.last_sky_attack = atk

        if atk == 1:
            self.atk1_wave = 0
            self._setup_floor_laser_wave()
        elif atk == 3:
            self.state = "P2_ATK3_WAVES"
            self.wave_spawn_count = 0
            self.wave_spawn_timer = 0.25
            self.pending_wave_side = -1
        elif atk == 4:
            self.state = "P2_ATK4_ORBS"
            self.orb_burst_count = 0
            self.orb_burst_timer = 0.20

    def _setup_floor_laser_wave(self, player_x=640):
        self.state = "P2_ATK1_PREP"
        self.state_timer = 0.58
        self.lasers_firing = False

        offsets = [-460, -230, 0, 230, 460]
        jitter = random.randint(-55, 55)
        columns = []
        for off in offsets:
            cx = max(90, min(1190, player_x + off + jitter))
            columns.append(pygame.Rect(cx - 19, 0, 38, self.floor_y))
        self.floor_lasers = columns

    def _start_attack_2(self):
        self.state = "P2_ATK2_PREP"
        self.state_timer = 0.78
        self.floor_lasers = []
        self.lasers_firing = False
        self.floor_fire_active = False

        self.temp_platforms = [
            pygame.Rect(110, 510, 210, 22),
            pygame.Rect(960, 510, 210, 22),
        ]

    def _hover_in_sky(self, dt, target_y=None):
        ty = self.sky_y if target_y is None else target_y
        self.pos.y += (ty - self.pos.y) * min(1.0, 6.0 * dt)

        self.pos.x += self.hover_dir * 210 * dt
        if self.pos.x <= 200:
            self.pos.x = 200
            self.hover_dir = 1
        elif self.pos.x >= 988:
            self.pos.x = 988
            self.hover_dir = -1

        self.rect.topleft = (round(self.pos.x), round(self.pos.y))

    def check_extra_hits(self, player):
        if self.phase == 1:
            return super().check_extra_hits(player)

        if self.lasers_firing:
            for beam in self.floor_lasers:
                if player.rect.colliderect(beam):
                    return player.take_damage(1, beam.centerx)

        if self.floor_fire_active and player.rect.colliderect(self.floor_fire_rect):
            return player.take_damage(1, self.rect.centerx)

        return False

    def update(self, dt, player, platforms, projectiles):
        if self.phase == 1:
            super().update(dt, player, platforms, projectiles)
            return

        self.update_timers(dt)
        self.state_timer -= dt
        self.facing = 1 if player.rect.centerx >= self.rect.centerx else -1

        # Alterna entre o olho vermelho de ataque e o voo com asas
        if self.state in ("P2_TRANSITION", "P2_ATK1_PREP", "P2_ATK2_PREP"):
            self.animator.play("telegraph", loop=True, fps=8)
        else:
            self.animator.play("fly", loop=True, fps=12)
        self.animator.update(dt)

        for wave in self.ground_waves:
            wave.update(dt, player)
        self.ground_waves = [w for w in self.ground_waves if w.alive]

        for orb in self.orbs:
            orb.update(dt, player)
        self.orbs = [o for o in self.orbs if o.alive]

        if self.state == "P2_TRANSITION":
            self._hover_in_sky(dt)
            if self.state_timer <= 0:
                self.state = "P2_SKY_MOVE"
                self.state_timer = 0.55

        elif self.state == "P2_SKY_MOVE":
            self._hover_in_sky(dt)
            if self.state_timer <= 0:
                self._start_next_sky_attack()

        elif self.state == "P2_ATK1_PREP":
            self._hover_in_sky(dt)
            if self.state_timer <= 0:
                self.state = "P2_ATK1_FIRE"
                self.state_timer = 0.22
                self.lasers_firing = True

        elif self.state == "P2_ATK1_FIRE":
            self._hover_in_sky(dt)
            if self.state_timer <= 0:
                self.lasers_firing = False
                self.atk1_wave += 1
                if self.atk1_wave < 3:
                    self._setup_floor_laser_wave(player.rect.centerx)
                else:
                    self._start_attack_2()

        elif self.state == "P2_ATK3_WAVES":
            self._hover_in_sky(dt)
            self.wave_spawn_timer -= dt
            if self.wave_spawn_timer <= 0 and self.wave_spawn_count < 3:
                if self.pending_wave_side == -1:
                    self.ground_waves.append(GroundWave(44, self.floor_y, direction=1))
                else:
                    self.ground_waves.append(GroundWave(1202, self.floor_y, direction=-1))
                self.pending_wave_side *= -1
                self.wave_spawn_count += 1
                self.wave_spawn_timer = 0.72

            if self.wave_spawn_count >= 3 and len(self.ground_waves) == 0:
                self._start_attack_2()

        elif self.state == "P2_ATK4_ORBS":
            self._hover_in_sky(dt)
            self.orb_burst_timer -= dt
            if self.orb_burst_timer <= 0 and self.orb_burst_count < 3:
                target = pygame.math.Vector2(player.rect.center)
                self.orbs.append(HomingOrb(self.rect.centerx, self.rect.bottom, target))
                self.orb_burst_count += 1
                self.orb_burst_timer = 0.65

            if self.orb_burst_count >= 3 and self.orb_burst_timer <= -0.45:
                self._start_attack_2()

        elif self.state == "P2_ATK2_PREP":
            target_x = 640 - self.rect.width // 2
            self.pos.x += (target_x - self.pos.x) * min(1.0, 8.0 * dt)
            self.pos.y += (140 - self.pos.y) * min(1.0, 8.0 * dt)
            self.rect.topleft = (round(self.pos.x), round(self.pos.y))

            if self.state_timer <= 0:
                self.state = "P2_ATK2_SLAM"

        elif self.state == "P2_ATK2_SLAM":
            self.pos.y += 1450 * dt
            if self.pos.y + self.rect.height >= self.floor_y:
                self.pos.y = self.floor_y - self.rect.height
                self.floor_fire_active = True
                self.state = "P2_ATK2_FIRE"
                self.state_timer = 2.6
            self.rect.topleft = (round(self.pos.x), round(self.pos.y))

        elif self.state == "P2_ATK2_FIRE":
            if self.state_timer <= 0:
                self.floor_fire_active = False
                self.temp_platforms = []
                self.state = "P2_ATK2_ASCEND"
                self.state_timer = 0.55

        elif self.state == "P2_ATK2_ASCEND":
            self._hover_in_sky(dt)
            if self.state_timer <= 0:
                self.state = "P2_SKY_MOVE"
                self.state_timer = 0.45

    def draw_environment_effects(self, surface):
        for plat in self.temp_platforms:
            pygame.draw.rect(surface, (115, 195, 235), plat, border_radius=4)
            pygame.draw.rect(surface, (220, 245, 255), plat, width=2, border_radius=4)

        if self.state == "P2_ATK2_PREP":
            warn_rect = pygame.Rect(40, self.floor_y - 10, 1200, 10)
            pygame.draw.rect(surface, (255, 150, 40), warn_rect)

        if self.floor_fire_active:
            pygame.draw.rect(surface, (240, 65, 35), self.floor_fire_rect)
            top_flame = pygame.Rect(40, self.floor_y - 22, 1200, 6)
            pygame.draw.rect(surface, (255, 210, 70), top_flame)

        if self.state == "P2_ATK1_PREP":
            for beam in self.floor_lasers:
                pygame.draw.line(
                    surface,
                    (255, 90, 90),
                    (beam.centerx, self.floor_y),
                    (beam.centerx, 0),
                    2,
                )
        elif self.lasers_firing:
            for beam in self.floor_lasers:
                pygame.draw.rect(surface, (235, 45, 85), beam)
                pygame.draw.rect(surface, (255, 245, 230), beam.inflate(-22, 0))

    def _draw_boss_hp_bar(self, surface):
        bar_w = 560
        bar_h = 14
        bar_x = (1280 - bar_w) // 2
        bar_y = 684
        hp_ratio = max(0, self.hp / self.max_hp)
        pygame.draw.rect(
            surface,
            (24, 24, 34),
            (bar_x - 2, bar_y - 2, bar_w + 4, bar_h + 4),
            border_radius=4,
        )
        pygame.draw.rect(
            surface,
            (215, 55, 85),
            (bar_x, bar_y, int(bar_w * hp_ratio), bar_h),
            border_radius=3,
        )

    def draw(self, surface):
        if self.phase == 1:
            super().draw(surface)
            self._draw_boss_hp_bar(surface)
            return

        for wave in self.ground_waves:
            wave.draw(surface)
        for orb in self.orbs:
            orb.draw(surface)

        has_sprite = self.animator.draw(
            surface,
            self.rect,
            facing=self.facing,
            flash=(self.flash_timer > 0),
            align="center",
        )

        if not has_sprite:
            color = (255, 255, 255) if self.flash_timer > 0 else (175, 40, 110)
            pygame.draw.rect(surface, color, self.rect, border_radius=4)

        self._draw_boss_hp_bar(surface)