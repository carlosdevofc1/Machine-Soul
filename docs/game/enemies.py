import pygame
from animator import Animator

PLAYER_BASE_SPEED = 420.0


class Projectile:
    def __init__(self, x, y, direction, speed=440, damage=1):
        self.pos = pygame.math.Vector2(x, y)
        self.rect = pygame.Rect(x - 8, y - 8, 16, 16)
        self.vel = (
            direction.normalize() * speed
            if direction.length() > 0
            else pygame.math.Vector2(-speed, 0)
        )
        self.damage = damage
        self.alive = True
        self.lifetime = 3.2
        self.facing = 1 if self.vel.x >= 0 else -1

        self.animator = Animator("assets/shooter", scale=1.0, default_fps=12)
        self.animator.play("projectile", loop=True)

    def update(self, dt, platforms):
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.alive = False
            return

        self.pos += self.vel * dt
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        self.animator.update(dt)

        for plat in platforms:
            if self.rect.colliderect(plat):
                self.alive = False
                break

    def draw(self, surface):
        if not self.animator.draw(
            surface, self.rect, facing=self.facing, align="center"
        ):
            pygame.draw.circle(surface, (255, 120, 45), self.rect.center, 8)
            pygame.draw.circle(surface, (255, 235, 180), self.rect.center, 4)


class Enemy:
    def __init__(
        self,
        x,
        y,
        w,
        h,
        hp,
        damage=1,
        knockback_force=360,
        knockback_duration=0.15,
    ):
        self.pos = pygame.math.Vector2(x, y)
        self.rect = pygame.Rect(x, y, w, h)
        self.vel = pygame.math.Vector2(0, 0)

        self.max_hp = hp
        self.hp = hp
        self.damage = damage
        self.facing = -1
        self.on_ground = False

        self.flash_timer = 0.0
        self.knockback_force = knockback_force
        self.knockback_duration = knockback_duration
        self.knockback_timer = 0.0

    @property
    def alive(self):
        return self.hp > 0

    def take_damage(self, amount, source_x):
        self.hp -= amount
        self.flash_timer = 0.1
        push_dir = 1 if self.rect.centerx >= source_x else -1
        if self.knockback_force > 0:
            self.vel.x = push_dir * self.knockback_force
            self.knockback_timer = self.knockback_duration

    def has_ground_ahead(self, platforms, direction=None):
        dir_x = self.facing if direction is None else direction
        check_x = self.rect.right + 6 if dir_x == 1 else self.rect.left - 6
        check_y = self.rect.bottom + 6
        for plat in platforms:
            if plat.collidepoint(check_x, check_y):
                return True
        return False

    def move_and_collide(self, dt, platforms, use_gravity=True):
        if use_gravity:
            self.vel.y = min(self.vel.y + 2000 * dt, 1000)

        self.pos.x += self.vel.x * dt
        self.rect.x = round(self.pos.x)
        hit_wall = False
        for plat in platforms:
            if self.rect.colliderect(plat):
                if self.vel.x > 0:
                    self.rect.right = plat.left
                elif self.vel.x < 0:
                    self.rect.left = plat.right
                self.vel.x = 0
                self.pos.x = self.rect.x
                hit_wall = True

        self.pos.y += self.vel.y * dt
        self.rect.y = round(self.pos.y)
        self.on_ground = False
        for plat in platforms:
            if self.rect.colliderect(plat):
                if self.vel.y > 0:
                    self.rect.bottom = plat.top
                    self.vel.y = 0
                    self.on_ground = True
                elif self.vel.y < 0:
                    self.rect.top = plat.bottom
                    self.vel.y = 0
                self.pos.y = self.rect.y

        return hit_wall

    def update_timers(self, dt):
        if self.flash_timer > 0:
            self.flash_timer -= dt
        if self.knockback_timer > 0:
            self.knockback_timer -= dt


class ChaserMinion(Enemy):
    """Minion básico: caminha até o jogador (45% da speed) e dá dano ao tocar."""

    def __init__(self, x, y):
        super().__init__(
            x,
            y,
            w=38,
            h=44,
            hp=30,
            damage=1,
            knockback_force=600,
            knockback_duration=0.22,
        )
        self.walk_speed = PLAYER_BASE_SPEED * 0.45
        self.animator = Animator("assets/chaser", scale=1.0, default_fps=10)
        self.animator.play("chase", loop=True)

    def update(self, dt, player, platforms, projectiles):
        self.update_timers(dt)

        if self.knockback_timer > 0:
            if self.vel.x > 0:
                self.vel.x = max(0, self.vel.x - 1600 * dt)
            elif self.vel.x < 0:
                self.vel.x = min(0, self.vel.x + 1600 * dt)
            self.move_and_collide(dt, platforms, use_gravity=True)
            self.animator.update(dt)
            return

        dx = player.rect.centerx - self.rect.centerx
        if abs(dx) > 6:
            self.facing = 1 if dx > 0 else -1
            if self.on_ground and not self.has_ground_ahead(platforms):
                self.vel.x = 0
            else:
                self.vel.x = self.facing * self.walk_speed
        else:
            self.vel.x = 0

        self.move_and_collide(dt, platforms, use_gravity=True)
        self.animator.play("chase", loop=True)
        self.animator.update(dt)

    def draw(self, surface):
        if not self.animator.draw(
            surface, self.rect, facing=self.facing, flash=(self.flash_timer > 0)
        ):
            color = (255, 255, 255) if self.flash_timer > 0 else (205, 130, 65)
            pygame.draw.rect(surface, color, self.rect)


class ShooterMinion(Enemy):
    """Anda para longe do player (40% da speed) e trava mira para atirar ao atingir distância."""

    def __init__(self, x, y):
        super().__init__(
            x,
            y,
            w=40,
            h=56,
            hp=30,
            damage=1,
            knockback_force=220,
            knockback_duration=0.12,
        )
        self.state = "IDLE"
        self.state_timer = 0.0

        self.retreat_speed = PLAYER_BASE_SPEED * 0.40
        self.safe_distance = 300
        self.max_range = 760
        self.windup_duration = 0.85
        self.cooldown_duration = 1.25

        self.aim_dir = pygame.math.Vector2(-1, 0)
        self.animator = Animator("assets/shooter", scale=1.0, default_fps=6)
        self.animator.play("idle", loop=True)

    def take_damage(self, amount, source_x):
        super().take_damage(amount, source_x)
        if self.state == "WINDUP":
            self.state = "IDLE"
            self.state_timer = 0.0

    def _lock_aim(self, player):
        to_player = pygame.math.Vector2(
            player.rect.centerx - self.rect.centerx,
            player.rect.centery - self.rect.centery,
        )
        if to_player.length() > 0:
            self.aim_dir = to_player.normalize()
            self.facing = 1 if self.aim_dir.x >= 0 else -1

    def _sync_animation(self, dt):
        if self.state == "RETREAT":
            self.animator.play("retreat", loop=True, fps=10)
        elif self.state == "WINDUP":
            self.animator.play("windup", loop=False, fps=4)
        else:
            self.animator.play("idle", loop=True, fps=5)
        self.animator.update(dt)

    def update(self, dt, player, platforms, projectiles):
        self.update_timers(dt)
        self.state_timer -= dt

        if self.knockback_timer > 0:
            self.move_and_collide(dt, platforms, use_gravity=True)
            self._sync_animation(dt)
            return

        dx = player.rect.centerx - self.rect.centerx
        dist = pygame.math.Vector2(dx, player.rect.centery - self.rect.centery).length()

        if self.state == "IDLE":
            self.vel.x = 0
            if dist <= self.max_range:
                if dist < self.safe_distance:
                    self.state = "RETREAT"
                else:
                    self._lock_aim(player)
                    self.state = "WINDUP"
                    self.state_timer = self.windup_duration

        elif self.state == "RETREAT":
            if dist > self.max_range:
                self.state = "IDLE"
                self.vel.x = 0
            elif dist >= self.safe_distance:
                self.vel.x = 0
                self._lock_aim(player)
                self.state = "WINDUP"
                self.state_timer = self.windup_duration
            else:
                away_dir = -1 if dx >= 0 else 1
                self.facing = away_dir
                if self.on_ground and not self.has_ground_ahead(platforms, direction=away_dir):
                    self.vel.x = 0
                    self._lock_aim(player)
                    self.state = "WINDUP"
                    self.state_timer = self.windup_duration
                else:
                    self.vel.x = away_dir * self.retreat_speed

        elif self.state == "WINDUP":
            self.vel.x = 0
            if self.state_timer <= 0:
                spawn_pos = pygame.math.Vector2(self.rect.center) + self.aim_dir * 22
                projectiles.append(
                    Projectile(spawn_pos.x, spawn_pos.y, self.aim_dir, speed=440)
                )
                self.state = "COOLDOWN"
                self.state_timer = self.cooldown_duration

        elif self.state == "COOLDOWN":
            self.vel.x = 0
            if self.state_timer <= 0:
                self.state = "IDLE"

        hit_wall = self.move_and_collide(dt, platforms, use_gravity=True)
        if hit_wall and self.state == "RETREAT":
            self.vel.x = 0
            self._lock_aim(player)
            self.state = "WINDUP"
            self.state_timer = self.windup_duration

        self._sync_animation(dt)

    def draw(self, surface):
        if self.state == "WINDUP":
            start_pos = pygame.math.Vector2(self.rect.center)
            end_pos = start_pos + self.aim_dir * self.max_range
            pygame.draw.line(surface, (255, 150, 60), start_pos, end_pos, 2)

        if not self.animator.draw(
            surface, self.rect, facing=self.facing, flash=(self.flash_timer > 0)
        ):
            color = (255, 255, 255) if self.flash_timer > 0 else (155, 75, 195)
            pygame.draw.rect(surface, color, self.rect)


class SuperMinion(Enemy):
    """Base da Fase 1 do Mini Boss (corte lento, investida terrestre e laser)."""

    def __init__(self, x, y):
        super().__init__(
            x,
            y,
            w=56,
            h=74,
            hp=100,
            damage=1,
            knockback_force=130,
            knockback_duration=0.08,
        )
        self.state = "IDLE"
        self.state_timer = 0.0

        self.detect_range = 780
        self.slash_range = 115
        self.lunge_range = 245
        self.chase_speed = 205
        self.lunge_speed = 720

        self.slash_windup_time = 0.65
        self.slash_active_time = 0.22
        self.lunge_windup_time = 0.45
        self.lunge_time = 0.24
        self.laser_track_time = 1.15
        self.laser_lock_time = 0.45
        self.laser_fire_time = 0.25
        self.recover_time = 0.55

        self.laser_cd = 2.8
        self.laser_cd_timer = 1.2
        self.slash_rect = pygame.Rect(0, 0, 0, 0)
        self.laser_origin = pygame.math.Vector2(self.rect.center)
        self.laser_dir = pygame.math.Vector2(-1, 0)

    def _update_slash_hitbox(self):
        w, h = 88, 64
        x = self.rect.right if self.facing == 1 else self.rect.left - w
        y = self.rect.centery - h // 2
        self.slash_rect = pygame.Rect(x, y, w, h)

    def check_extra_hits(self, player):
        if self.state == "LASER_FIRE":
            end_pos = self.laser_origin + self.laser_dir * 1600
            if player.rect.inflate(16, 16).clipline(self.laser_origin, end_pos):
                return player.take_damage(self.damage, self.rect.centerx)
        elif self.state == "SLASH_ACTIVE":
            if player.rect.colliderect(self.slash_rect):
                return player.take_damage(self.damage, self.rect.centerx)
        return False

    def update(self, dt, player, platforms, projectiles):
        self.update_timers(dt)
        self.state_timer -= dt
        if self.laser_cd_timer > 0:
            self.laser_cd_timer -= dt

        dx = player.rect.centerx - self.rect.centerx
        dy = abs(player.rect.centery - self.rect.centery)

        if self.state == "IDLE":
            if self.knockback_timer <= 0:
                self.vel.x = 0
            if abs(dx) <= self.detect_range:
                self.state = "CHASE"

        elif self.state == "CHASE":
            if self.knockback_timer <= 0:
                self.facing = 1 if dx >= 0 else -1

                if abs(dx) <= self.slash_range and dy <= 85 and self.on_ground:
                    self.state = "SLASH_WINDUP"
                    self.state_timer = self.slash_windup_time
                    self.vel.x = 0
                elif abs(dx) <= self.lunge_range and dy <= 85 and self.on_ground:
                    self.state = "LUNGE_WINDUP"
                    self.state_timer = self.lunge_windup_time
                    self.vel.x = 0
                elif self.laser_cd_timer <= 0 and abs(dx) > self.lunge_range:
                    self.state = "LASER_TRACK"
                    self.state_timer = self.laser_track_time
                    self.vel.x = 0
                else:
                    if self.on_ground and not self.has_ground_ahead(platforms):
                        self.vel.x = 0
                    else:
                        self.vel.x = self.facing * self.chase_speed

        elif self.state == "SLASH_WINDUP":
            if self.knockback_timer <= 0:
                self.vel.x = 0
            self._update_slash_hitbox()
            if self.state_timer <= 0:
                self.state = "SLASH_ACTIVE"
                self.state_timer = self.slash_active_time

        elif self.state == "SLASH_ACTIVE":
            if self.knockback_timer <= 0:
                self.vel.x = 0
            self._update_slash_hitbox()
            if self.state_timer <= 0:
                self.state = "RECOVER"
                self.state_timer = self.recover_time

        elif self.state == "LUNGE_WINDUP":
            if self.knockback_timer <= 0:
                self.vel.x = 0
            if self.state_timer <= 0:
                self.state = "LUNGE"
                self.state_timer = self.lunge_time
                self.vel.x = self.facing * self.lunge_speed

        elif self.state == "LUNGE":
            self.vel.x = self.facing * self.lunge_speed
            if self.on_ground and not self.has_ground_ahead(platforms):
                self.vel.x = 0
            if self.state_timer <= 0:
                self.state = "RECOVER"
                self.state_timer = self.recover_time
                self.vel.x = 0

        elif self.state == "LASER_TRACK":
            if self.knockback_timer <= 0:
                self.vel.x = 0
            self.laser_origin.update(self.rect.centerx, self.rect.centery)
            to_player = pygame.math.Vector2(
                player.rect.centerx - self.laser_origin.x,
                player.rect.centery - self.laser_origin.y,
            )
            if to_player.length() > 0:
                self.laser_dir = to_player.normalize()
                self.facing = 1 if self.laser_dir.x >= 0 else -1

            if self.state_timer <= 0:
                self.state = "LASER_LOCK"
                self.state_timer = self.laser_lock_time

        elif self.state == "LASER_LOCK":
            if self.knockback_timer <= 0:
                self.vel.x = 0
            self.laser_origin.update(self.rect.centerx, self.rect.centery)
            if self.state_timer <= 0:
                self.state = "LASER_FIRE"
                self.state_timer = self.laser_fire_time

        elif self.state == "LASER_FIRE":
            if self.knockback_timer <= 0:
                self.vel.x = 0
            self.laser_origin.update(self.rect.centerx, self.rect.centery)
            if self.state_timer <= 0:
                self.state = "RECOVER"
                self.state_timer = self.recover_time
                self.laser_cd_timer = self.laser_cd

        elif self.state == "RECOVER":
            if self.knockback_timer <= 0:
                self.vel.x = 0
            if self.state_timer <= 0:
                self.state = "CHASE"

        hit_wall = self.move_and_collide(dt, platforms, use_gravity=True)
        if hit_wall and self.state == "LUNGE":
            self.state = "RECOVER"
            self.state_timer = self.recover_time

        self.laser_origin.update(self.rect.centerx, self.rect.centery)

    def draw(self, surface):
        end_pos = self.laser_origin + self.laser_dir * 1600
        if self.state == "LASER_TRACK":
            pygame.draw.line(surface, (255, 75, 75), self.laser_origin, end_pos, 2)
        elif self.state == "LASER_LOCK":
            pygame.draw.line(surface, (255, 230, 85), self.laser_origin, end_pos, 4)
        elif self.state == "LASER_FIRE":
            pygame.draw.line(surface, (235, 45, 75), self.laser_origin, end_pos, 22)
            pygame.draw.line(surface, (255, 250, 235), self.laser_origin, end_pos, 8)

        if self.state == "SLASH_WINDUP":
            pygame.draw.rect(surface, (255, 200, 90), self.slash_rect, width=2)
        elif self.state == "SLASH_ACTIVE":
            pygame.draw.rect(surface, (255, 110, 70), self.slash_rect)

        if self.flash_timer > 0:
            color = (255, 255, 255)
        elif self.state in ("LUNGE_WINDUP", "SLASH_WINDUP"):
            color = (255, 165, 45)
        elif self.state in ("LUNGE", "SLASH_ACTIVE"):
            color = (240, 50, 60)
        elif self.state in ("LASER_TRACK", "LASER_LOCK"):
            color = (195, 70, 220)
        else:
            color = (122, 54, 123)

        pygame.draw.rect(surface, color, self.rect, border_radius=4)
        pygame.draw.rect(surface, (244, 180, 27), self.rect, width=2, border_radius=4)
        eye_x = self.rect.right - 16 if self.facing == 1 else self.rect.left + 8
        pygame.draw.rect(surface, (255, 213, 65), (eye_x, self.rect.top + 16, 8, 8))