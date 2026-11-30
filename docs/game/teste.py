from pathlib import Path
import sys
import pygame
from player import Player
from enemies import ChaserMinion, ShooterMinion
from miniboss import IntermediateBoss
from animator import Animator

WIDTH, HEIGHT = 1280, 720
FPS = 120
BASE_DIR = Path(__file__).resolve().parent

SCENARIO_NAMES = ["main_hall", "corridor", "boss_room"]
SCENARIO_LABELS = {
    "main_hall": "Sala Principal",
    "corridor": "Corredor",
    "boss_room": "Sala do Boss",
}


def load_tile(rel_path):
    full_path = BASE_DIR / rel_path
    if full_path.exists():
        return pygame.image.load(str(full_path)).convert_alpha()
    return None


def reset_arena(wave=1):
    player = Player(160, 400)
    if wave == 1:
        enemies = [
            ChaserMinion(560, HEIGHT - 104),
            ShooterMinion(840, 304),
        ]
    elif wave == 2:
        enemies = [
            ChaserMinion(480, HEIGHT - 104),
            ChaserMinion(760, HEIGHT - 104),
            ShooterMinion(420, 424),
            ShooterMinion(860, 304),
        ]
    else:
        enemies = [
            IntermediateBoss(940, HEIGHT - 144),
        ]
    projectiles = []
    return player, enemies, projectiles


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Soulslike MVP")
    clock = pygame.time.Clock()
    title_font = pygame.font.SysFont(None, 36)
    small_font = pygame.font.SysFont(None, 22)

    floor_rect = pygame.Rect(0, HEIGHT - 60, WIDTH, 60)
    left_wall = pygame.Rect(0, 0, 40, HEIGHT)
    right_wall = pygame.Rect(WIDTH - 40, 0, 40, HEIGHT)
    floating_platforms = [
        pygame.Rect(350, 480, 220, 25),
        pygame.Rect(700, 360, 220, 25),
    ]
    base_platforms = [floor_rect, left_wall, right_wall] + floating_platforms

    # Carrega os 3 cenários animados (640x360 -> 1280x720) e tiles
    bg_animator = Animator("assets/backgrounds", scale=2.0, default_fps=6)
    scenario_idx = 0
    bg_animator.play(SCENARIO_NAMES[scenario_idx], loop=True)

    floor_tile = load_tile("assets/tiles/floor.png")
    platform_tile = load_tile("assets/tiles/platform.png")

    current_wave = 1
    player, enemies, projectiles = reset_arena(current_wave)
    hitstop_timer = 0.0

    while True:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    player, enemies, projectiles = reset_arena(current_wave)
                    hitstop_timer = 0.0
                elif event.key == pygame.K_b:
                    scenario_idx = (scenario_idx + 1) % len(SCENARIO_NAMES)
                    bg_animator.play(SCENARIO_NAMES[scenario_idx], loop=True)
                elif event.key == pygame.K_1:
                    current_wave = 1
                    scenario_idx = 0
                    bg_animator.play(SCENARIO_NAMES[scenario_idx], loop=True)
                    player, enemies, projectiles = reset_arena(current_wave)
                    hitstop_timer = 0.0
                elif event.key == pygame.K_2:
                    current_wave = 2
                    scenario_idx = 1
                    bg_animator.play(SCENARIO_NAMES[scenario_idx], loop=True)
                    player, enemies, projectiles = reset_arena(current_wave)
                    hitstop_timer = 0.0
                elif event.key == pygame.K_3:
                    current_wave = 3
                    scenario_idx = 2
                    bg_animator.play(SCENARIO_NAMES[scenario_idx], loop=True)
                    player, enemies, projectiles = reset_arena(current_wave)
                    hitstop_timer = 0.0
                elif player.hp > 0:
                    if event.key in (pygame.K_SPACE, pygame.K_z):
                        player.request_jump()
                    elif event.key in (pygame.K_LSHIFT, pygame.K_c):
                        player.start_dash()
                    elif event.key in (pygame.K_j, pygame.K_x):
                        player.start_attack()

            if event.type == pygame.KEYUP and player.hp > 0:
                if event.key in (pygame.K_SPACE, pygame.K_z):
                    player.cut_jump()

        bg_animator.update(dt)

        extra_platforms = []
        for enemy in enemies:
            if hasattr(enemy, "get_temp_platforms"):
                extra_platforms.extend(enemy.get_temp_platforms())
        all_platforms = base_platforms + extra_platforms

        if hitstop_timer > 0:
            hitstop_timer -= dt
        elif player.hp > 0:
            player.update(dt, all_platforms)

            for enemy in enemies:
                enemy.update(dt, player, all_platforms, projectiles)

                # Ataque do slime em forma de lança
                if (
                    player.is_attacking
                    and not player.hit_registered
                    and player.attack_rect.colliderect(enemy.rect)
                ):
                    player.hit_registered = True
                    enemy.take_damage(player.damage, player.rect.centerx)
                    hitstop_timer = 0.05

                    if player.attack_dir == "down":
                        player.vel.y = -620
                        player.restore_air_jump()
                    elif player.attack_dir == "side":
                        player.pos.x -= player.facing * 16

                # Dano de contato ou golpes especiais do inimigo/boss
                if enemy.alive:
                    hit_contact = (
                        not player.is_dashing
                        and player.rect.colliderect(enemy.rect)
                        and player.take_damage(enemy.damage, enemy.rect.centerx)
                    )
                    hit_extra = hasattr(enemy, "check_extra_hits") and enemy.check_extra_hits(player)
                    if hit_contact or hit_extra:
                        hitstop_timer = 0.07

            for proj in projectiles:
                proj.update(dt, all_platforms)
                if proj.alive and player.rect.colliderect(proj.rect):
                    proj.alive = False
                    if player.take_damage(proj.damage, proj.rect.centerx):
                        hitstop_timer = 0.07

            enemies = [e for e in enemies if e.alive]
            projectiles = [p for p in projectiles if p.alive]

        # 1. Fundo animado
        bg_frame = bg_animator.get_current_frame()
        if bg_frame is not None:
            screen.blit(bg_frame, (0, 0))
        else:
            screen.fill((18, 19, 28))

        # 2. Chão, paredes e plataformas
        if floor_tile is not None:
            for tx in range(0, WIDTH, floor_tile.get_width()):
                screen.blit(floor_tile, (tx, floor_rect.y))
        else:
            pygame.draw.rect(screen, (36, 40, 58), floor_rect)

        for wall in (left_wall, right_wall):
            pygame.draw.rect(screen, (28, 31, 46), wall)
            pygame.draw.rect(screen, (74, 83, 112), wall, width=2)

        for plat in floating_platforms:
            if platform_tile is not None:
                screen.blit(platform_tile, plat.topleft)
            else:
                pygame.draw.rect(screen, (52, 58, 82), plat)

        # 3. Efeitos de cenário do Boss (lasers verticais, plataformas temporárias, fogo)
        for enemy in enemies:
            if hasattr(enemy, "draw_environment_effects"):
                enemy.draw_environment_effects(screen)

        # 4. Inimigos, projéteis e jogador
        for enemy in enemies:
            enemy.draw(screen)

        for proj in projectiles:
            proj.draw(screen)

        if player.hp > 0:
            player.draw(screen)

        # 5. HUD Minimalista
        for i in range(player.max_hp):
            mask_rect = pygame.Rect(60 + i * 30, 22, 20, 24)
            if i < player.hp:
                pygame.draw.rect(screen, (78, 255, 152), mask_rect, border_radius=4)
                pygame.draw.rect(screen, (220, 255, 235), mask_rect, width=2, border_radius=4)
            else:
                pygame.draw.rect(screen, (74, 83, 112), mask_rect, width=2, border_radius=4)

        room_label = SCENARIO_LABELS[SCENARIO_NAMES[scenario_idx]]
        hint = small_font.render(
            f"Sala: {room_label}   |   [1] Sala Principal  [2] Corredor  [3] Boss  [B] Fundo  [R] Reiniciar",
            True,
            (185, 195, 215),
        )
        screen.blit(hint, (WIDTH - hint.get_width() - 56, 24))

        if player.hp <= 0:
            msg = title_font.render("VOCÊ MORREU - Pressione R para reiniciar", True, (235, 80, 80))
            screen.blit(msg, msg.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
        elif len(enemies) == 0:
            msg = title_font.render("SALA LIMPA - Pressione [1], [2], [3] ou [R]", True, (110, 230, 150))
            screen.blit(msg, msg.get_rect(center=(WIDTH // 2, HEIGHT // 2)))

        pygame.display.flip()


if __name__ == "__main__":
    main()