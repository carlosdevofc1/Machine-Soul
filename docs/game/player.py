import pygame
from animator import Animator


class Player:
    def __init__(self, x, y):
        self.pos = pygame.math.Vector2(x, y)
        self.rect = pygame.Rect(x, y, 36, 54)
        self.vel = pygame.math.Vector2(0, 0)

        # Vida e invulnerabilidade
        self.max_hp = 5
        self.hp = self.max_hp
        self.invuln_duration = 1.0
        self.invuln_timer = 0.0
        self.knockback_timer = 0.0

        # Movimentação horizontal
        self.max_speed = 420
        self.accel = 3600
        self.friction = 4200
        self.facing = 1

        # Pulo, gravidade e Pulo Duplo padrão
        self.jump_force = -960
        self.gravity = 2200
        self.fall_gravity_mult = 1.45
        self.max_fall_speed = 1100
        self.on_ground = False
        self.max_air_jumps = 1
        self.air_jumps_left = self.max_air_jumps
        self.double_jump_fx_timer = 0.0
        self.double_jump_fx_pos = (0, 0)

        # Coyote Time e Jump Buffer
        self.coyote_time = 0.10
        self.coyote_timer = 0.0
        self.jump_buffer_time = 0.12
        self.jump_buffer_timer = 0.0

        # Combate
        self.damage = 10

        # Dash
        self.dash_speed = 950
        self.dash_duration = 0.16
        self.dash_cooldown = 0.65
        self.dash_timer = 0.0
        self.dash_cd_timer = 0.0
        self.is_dashing = False

        # Ataque (corpo moldado em lança)
        self.attack_duration = 0.15
        self.attack_cooldown = 0.30
        self.attack_timer = 0.0
        self.attack_cd_timer = 0.0
        self.is_attacking = False
        self.attack_rect = pygame.Rect(0, 0, 0, 0)
        self.attack_dir = "side"
        self.hit_registered = False

        # Animador (escala 2x para transformar 32x32 em 64x64)
        self.animator = Animator("assets/player", scale=2.0, default_fps=12)
        self.animator.play("idle", loop=True, fps=6)

    @property
    def is_invulnerable(self):
        return self.is_dashing or self.invuln_timer > 0

    def restore_air_jump(self):
        self.air_jumps_left = self.max_air_jumps

    def take_damage(self, amount, source_x):
        if self.is_invulnerable or self.hp <= 0:
            return False

        self.hp = max(0, self.hp - amount)
        self.invuln_timer = self.invuln_duration
        self.knockback_timer = 0.16
        self.is_dashing = False

        push_dir = 1 if self.rect.centerx >= source_x else -1
        self.vel.x = push_dir * 420
        self.vel.y = -360
        return True

    def handle_input(self, dt):
        keys = pygame.key.get_pressed()

        if not self.is_dashing and self.knockback_timer <= 0:
            move_x = 0
            if keys[pygame.K_a] or keys[pygame.K_LEFT]:
                move_x -= 1
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                move_x += 1

            if move_x != 0:
                self.facing = move_x
                target_vx = move_x * self.max_speed
                if self.vel.x < target_vx:
                    self.vel.x = min(self.vel.x + self.accel * dt, target_vx)
                elif self.vel.x > target_vx:
                    self.vel.x = max(self.vel.x - self.accel * dt, target_vx)
            else:
                if self.vel.x > 0:
                    self.vel.x = max(self.vel.x - self.friction * dt, 0)
                elif self.vel.x < 0:
                    self.vel.x = min(self.vel.x + self.friction * dt, 0)

    def request_jump(self):
        if self.is_dashing or self.knockback_timer > 0:
            self.jump_buffer_timer = self.jump_buffer_time
            return

        if self.coyote_timer > 0:
            self._execute_jump(is_air=False)
        elif self.air_jumps_left > 0:
            self.air_jumps_left -= 1
            self._execute_jump(is_air=True)
        else:
            self.jump_buffer_timer = self.jump_buffer_time

    def _execute_jump(self, is_air=False):
        self.vel.y = self.jump_force * (0.92 if is_air else 1.0)
        self.on_ground = False
        self.coyote_timer = 0.0
        self.jump_buffer_timer = 0.0
        if is_air:
            self.double_jump_fx_timer = 0.18
            self.double_jump_fx_pos = (self.rect.centerx, self.rect.bottom)

    def cut_jump(self):
        if self.vel.y < -250:
            self.vel.y *= 0.45

    def start_dash(self):
        if self.dash_cd_timer <= 0 and not self.is_dashing and self.knockback_timer <= 0:
            self.is_dashing = True
            self.dash_timer = self.dash_duration
            self.dash_cd_timer = self.dash_cooldown
            self.vel.y = 0
            self.vel.x = self.facing * self.dash_speed

    def start_attack(self):
        if self.attack_cd_timer <= 0 and not self.is_attacking:
            self.is_attacking = True
            self.attack_timer = self.attack_duration
            self.attack_cd_timer = self.attack_cooldown
            self.hit_registered = False

            keys = pygame.key.get_pressed()
            if keys[pygame.K_w] or keys[pygame.K_UP]:
                self.attack_dir = "up"
            elif (keys[pygame.K_s] or keys[pygame.K_DOWN]) and not self.on_ground:
                self.attack_dir = "down"
            else:
                self.attack_dir = "side"

            self.update_attack_hitbox()

    def update_attack_hitbox(self):
        if self.attack_dir == "side":
            w, h = 72, 36
            x = self.rect.right if self.facing == 1 else self.rect.left - w
            y = self.rect.centery - h // 2
        elif self.attack_dir == "up":
            w, h = 44, 70
            x = self.rect.centerx - w // 2
            y = self.rect.top - h
        elif self.attack_dir == "down":
            w, h = 44, 70
            x = self.rect.centerx - w // 2
            y = self.rect.bottom
        self.attack_rect = pygame.Rect(x, y, w, h)

    def _sync_animation(self, dt):
        if self.is_attacking:
            if self.attack_dir == "up":
                self.animator.play("attack_up", loop=False, fps=20)
            elif self.attack_dir == "down":
                self.animator.play("attack_down", loop=False, fps=20)
            else:
                self.animator.play("attack", loop=False, fps=20)
        elif self.is_dashing:
            self.animator.play("dash", loop=False, fps=16)
        elif not self.on_ground:
            if self.vel.y < 0:
                self.animator.play("jump", loop=False, fps=12)
            else:
                self.animator.play("fall", loop=True, fps=10)
        elif abs(self.vel.x) > 20:
            self.animator.play("run", loop=True, fps=12)
        else:
            self.animator.play("idle", loop=True, fps=6)

        self.animator.update(dt)

    def update(self, dt, platforms):
        if self.invuln_timer > 0:
            self.invuln_timer -= dt
        if self.knockback_timer > 0:
            self.knockback_timer -= dt
        if self.dash_cd_timer > 0:
            self.dash_cd_timer -= dt
        if self.attack_cd_timer > 0:
            self.attack_cd_timer -= dt
        if self.jump_buffer_timer > 0:
            self.jump_buffer_timer -= dt
        if self.double_jump_fx_timer > 0:
            self.double_jump_fx_timer -= dt

        if self.is_dashing:
            self.dash_timer -= dt
            if self.dash_timer <= 0:
                self.is_dashing = False

        if self.is_attacking:
            self.attack_timer -= dt
            self.update_attack_hitbox()
            if self.attack_timer <= 0:
                self.is_attacking = False

        self.handle_input(dt)
        if not self.is_dashing:
            grav = self.gravity * (self.fall_gravity_mult if self.vel.y > 0 else 1.0)
            self.vel.y = min(self.vel.y + grav * dt, self.max_fall_speed)

        # Movimento Horizontal + Colisão
        self.pos.x += self.vel.x * dt
        self.rect.x = round(self.pos.x)
        for plat in platforms:
            if self.rect.colliderect(plat):
                if self.vel.x > 0:
                    self.rect.right = plat.left
                elif self.vel.x < 0:
                    self.rect.left = plat.right
                self.vel.x = 0
                self.pos.x = self.rect.x

        # Movimento Vertical + Colisão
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

        if self.on_ground:
            self.coyote_timer = self.coyote_time
            self.restore_air_jump()
            if self.jump_buffer_timer > 0 and not self.is_dashing:
                self._execute_jump(is_air=False)
        else:
            self.coyote_timer -= dt

        self._sync_animation(dt)

    def draw(self, surface):
        if self.double_jump_fx_timer > 0:
            fx_w = int(46 * (self.double_jump_fx_timer / 0.18))
            fx_rect = pygame.Rect(
                self.double_jump_fx_pos[0] - fx_w // 2,
                self.double_jump_fx_pos[1] - 3,
                fx_w,
                6,
            )
            pygame.draw.ellipse(surface, (165, 255, 215), fx_rect)

        if self.invuln_timer > 0 and int(self.invuln_timer * 20) % 2 == 0:
            return

        y_off = 76 if (self.is_attacking and self.attack_dir == "down") else 0
        has_sprite = self.animator.draw(
            surface, self.rect, facing=self.facing, offset_y=y_off
        )

        if not has_sprite:
            color = (100, 220, 255) if self.is_dashing else (78, 255, 152)
            pygame.draw.rect(surface, color, self.rect)
            if self.is_attacking:
                pygame.draw.rect(surface, (220, 255, 255), self.attack_rect)