import math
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

current_music_file = None


def play_music(track_name="bgm", volume=0.35):
    global current_music_file
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
    except pygame.error as e:
        print(f"[Áudio] Falha ao iniciar mixer: {e}")
        return

    audio_dir = BASE_DIR / "assets" / "audio"
    candidates = [
        audio_dir / f"{track_name}.ogg",
        audio_dir / f"{track_name}.mp3",
        audio_dir / "bgm.ogg",
        audio_dir / "bgm.mp3",
    ]

    for path in candidates:
        if path.exists():
            if current_music_file != path:
                try:
                    pygame.mixer.music.load(str(path))
                    pygame.mixer.music.set_volume(volume)
                    pygame.mixer.music.play(-1)
                    current_music_file = path
                except pygame.error as e:
                    print(f"[Áudio] Erro ao carregar {path.name}: {e}")
            return


def load_tile(rel_path):
    full_path = BASE_DIR / rel_path
    if full_path.exists():
        return pygame.image.load(str(full_path)).convert_alpha()
    return None


# Configuração linear das 3 salas do jogo
ROOMS = [
    {
        "bg": "main_hall",
        "title": "1/3 - Átrio em Ruínas",
        "platforms": [
            pygame.Rect(350, 480, 220, 25),
            pygame.Rect(700, 360, 220, 25),
        ],
        "spawn_enemies": lambda: [
            ChaserMinion(620, HEIGHT - 104),
            ShooterMinion(810, 360 - 56),
        ],
    },
    {
        "bg": "corridor",
        "title": "2/3 - Corredor Subterrâneo",
        "platforms": [
            pygame.Rect(240, 500, 220, 25),
            pygame.Rect(530, 390, 220, 25),
            pygame.Rect(820, 500, 220, 25),
        ],
        "spawn_enemies": lambda: [
            ChaserMinion(460, HEIGHT - 104),
            ChaserMinion(880, HEIGHT - 104),
            ShooterMinion(620, 390 - 56),
            ShooterMinion(910, 500 - 56),
        ],
    },
    {
        "bg": "boss_room",
        "title": "3/3 - Cúpula do Reator",
        "platforms": [
            pygame.Rect(160, 370, 220, 25),
            pygame.Rect(900, 370, 220, 25),
        ],
        "spawn_enemies": lambda: [
            IntermediateBoss(940, HEIGHT - 144),
        ],
    },
]


def load_room(room_idx, bg_animator, keep_hp=None):
    room = ROOMS[room_idx]
    bg_animator.play(room["bg"], loop=True)
    play_music(room["bg"])

    player = Player(90, HEIGHT - 60 - 54)
    if keep_hp is not None:
        player.hp = max(1, min(player.max_hp, keep_hp))

    floating_platforms = [p.copy() for p in room["platforms"]]
    enemies = room["spawn_enemies"]()
    projectiles = []
    return player, floating_platforms, enemies, projectiles

def play_music(track_name="bgm", volume=0.35):
    global current_music_file
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
    except pygame.error as e:
        print(f"[Áudio] Erro no mixer: {e}")
        return

    audio_dir = BASE_DIR / "assets" / "audio"
    candidates = [
        audio_dir / f"{track_name}.ogg",
        audio_dir / f"{track_name}.mp3",
        audio_dir / f"{track_name}.wav",
        audio_dir / "bgm.ogg",
        audio_dir / "bgm.mp3",
        audio_dir / "bgm.wav",
    ]

    for path in candidates:
        if path.exists():
            if current_music_file != path:
                try:
                    pygame.mixer.music.load(str(path))
                    pygame.mixer.music.set_volume(volume)
                    pygame.mixer.music.play(-1)
                    current_music_file = path
                    print(f"[Áudio] Tocando: {path.name}")
                except pygame.error as e:
                    print(f"[Áudio] Falha ao abrir {path.name}: {e}")
            return

    print(f"[Áudio] Nenhum arquivo encontrado em {audio_dir}")

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Soulslike 2D - Campanha")
    clock = pygame.time.Clock()
    title_font = pygame.font.SysFont(None, 42)
    small_font = pygame.font.SysFont(None, 24)

    floor_rect = pygame.Rect(0, HEIGHT - 60, WIDTH, 60)
    left_wall = pygame.Rect(0, 0, 40, HEIGHT)
    right_wall = pygame.Rect(WIDTH - 40, 0, 40, HEIGHT)
    # Área de saída na base da parede direita
    exit_door_rect = pygame.Rect(WIDTH - 48, HEIGHT - 60 - 116, 48, 116)

    bg_animator = Animator("assets/backgrounds", scale=2.0, default_fps=6)
    floor_tile = load_tile("assets/tiles/floor.png")
    platform_tile = load_tile("assets/tiles/platform.png")

    room_idx = 0
    player, floating_platforms, enemies, projectiles = load_room(room_idx, bg_animator)

    hitstop_timer = 0.0
    is_muted = False
    game_won = False

    # Controle de transição suave (fade) entre salas
    transition_state = "NONE"  # "NONE", "FADE_OUT", "FADE_IN"
    transition_alpha = 0.0
    fade_surface = pygame.Surface((WIDTH, HEIGHT))
    fade_surface.fill((10, 12, 16))

    while True:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        is_last_room = room_idx == len(ROOMS) - 1
        room_cleared = len(enemies) == 0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    room_idx = 0
                    game_won = False
                    transition_state = "NONE"
                    transition_alpha = 0.0
                    hitstop_timer = 0.0
                    player, floating_platforms, enemies, projectiles = load_room(
                        room_idx, bg_animator
                    )
                elif event.key == pygame.K_m:
                    is_muted = not is_muted
                    pygame.mixer.music.set_volume(0.0 if is_muted else 0.35)
                elif player.hp > 0 and not game_won and transition_state == "NONE":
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

        # Lógica da transição entre salas
        if transition_state == "FADE_OUT":
            transition_alpha = min(255.0, transition_alpha + 900 * dt)
            if transition_alpha >= 255.0:
                room_idx += 1
                player, floating_platforms, enemies, projectiles = load_room(
                    room_idx, bg_animator, keep_hp=player.hp
                )
                transition_state = "FADE_IN"
        elif transition_state == "FADE_IN":
            transition_alpha = max(0.0, transition_alpha - 900 * dt)
            if transition_alpha <= 0.0:
                transition_state = "NONE"

        extra_platforms = []
        for enemy in enemies:
            if hasattr(enemy, "get_temp_platforms"):
                extra_platforms.extend(enemy.get_temp_platforms())
        all_platforms = [floor_rect, left_wall, right_wall] + floating_platforms + extra_platforms

        if hitstop_timer > 0:
            hitstop_timer -= dt
        elif player.hp > 0 and not game_won and transition_state == "NONE":
            player.update(dt, all_platforms)

            for enemy in enemies:
                enemy.update(dt, player, all_platforms, projectiles)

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

            # Verifica limpeza da sala e entrada no portal
            if len(enemies) == 0:
                if is_last_room:
                    game_won = True
                elif player.rect.colliderect(exit_door_rect):
                    transition_state = "FADE_OUT"

        # ----------------------------------------------------- RENDERIZAÇÃO
        # 1. Fundo animado
        bg_frame = bg_animator.get_current_frame()
        if bg_frame is not None:
            screen.blit(bg_frame, (0, 0))
        else:
            screen.fill((24, 38, 42))

        # 2. Chão, paredes e plataformas
        if floor_tile is not None:
            for tx in range(0, WIDTH, floor_tile.get_width()):
                screen.blit(floor_tile, (tx, floor_rect.y))
        else:
            pygame.draw.rect(screen, (44, 50, 52), floor_rect)

        for wall in (left_wall, right_wall):
            pygame.draw.rect(screen, (26, 32, 34), wall)
            pygame.draw.rect(screen, (66, 74, 76), wall, width=2)

        # 3. Porta de saída na parede direita (salas 1 e 2)
        if not is_last_room:
            pygame.draw.rect(screen, (14, 18, 20), exit_door_rect)
            if len(enemies) > 0:
                # Trancada: barras vermelhas enquanto há inimigos vivos
                pygame.draw.rect(screen, (185, 55, 65), exit_door_rect, width=3)
                for bar_y in range(exit_door_rect.top + 16, exit_door_rect.bottom - 10, 22):
                    pygame.draw.line(
                        screen,
                        (220, 65, 75),
                        (exit_door_rect.left + 4, bar_y),
                        (exit_door_rect.right - 4, bar_y),
                        3,
                    )
            else:
                # Aberta: brilho verde-menta e seta animada indicando passagem
                pulse = int(35 * math.sin(pygame.time.get_ticks() * 0.008))
                glow_col = (78, min(255, 220 + pulse), 152)
                pygame.draw.rect(screen, glow_col, exit_door_rect)
                pygame.draw.rect(screen, (220, 255, 235), exit_door_rect, width=3)

                arrow_offset = int(6 * math.sin(pygame.time.get_ticks() * 0.01))
                arrow_txt = small_font.render("AVANCE >>", True, (195, 245, 130))
                screen.blit(
                    arrow_txt,
                    (
                        exit_door_rect.left - arrow_txt.get_width() - 12 + arrow_offset,
                        exit_door_rect.centery - arrow_txt.get_height() // 2,
                    ),
                )

        for plat in floating_platforms:
            if platform_tile is not None:
                screen.blit(platform_tile, plat.topleft)
            else:
                pygame.draw.rect(screen, (66, 74, 76), plat)

        # 4. Efeitos de cenário do Boss
        for enemy in enemies:
            if hasattr(enemy, "draw_environment_effects"):
                enemy.draw_environment_effects(screen)

        # 5. Inimigos, projéteis e jogador
        for enemy in enemies:
            enemy.draw(screen)

        for proj in projectiles:
            proj.draw(screen)

        if player.hp > 0:
            player.draw(screen)

        # 6. HUD Minimalista
        for i in range(player.max_hp):
            mask_rect = pygame.Rect(60 + i * 30, 22, 20, 24)
            if i < player.hp:
                pygame.draw.rect(screen, (78, 255, 152), mask_rect, border_radius=4)
                pygame.draw.rect(screen, (220, 255, 235), mask_rect, width=2, border_radius=4)
            else:
                pygame.draw.rect(screen, (66, 74, 76), mask_rect, width=2, border_radius=4)

        room_title = ROOMS[room_idx]["title"]
        status_txt = "Saída Liberada ->" if (len(enemies) == 0 and not is_last_room) else f"Inimigos: {len(enemies)}"
        hud_info = small_font.render(
            f"{room_title}   |   {status_txt}   |   [M] Som   [R] Reiniciar",
            True,
            (205, 220, 210),
        )
        screen.blit(hud_info, (WIDTH - hud_info.get_width() - 56, 24))

        if player.hp <= 0:
            msg = title_font.render("VOCÊ MORREU - Pressione [R] para recomeçar", True, (235, 80, 80))
            screen.blit(msg, msg.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
        elif game_won:
            msg = title_font.render("CÚPULA PURIFICADA! Você venceu! Pressione [R] para jogar de novo", True, (138, 245, 150))
            screen.blit(msg, msg.get_rect(center=(WIDTH // 2, HEIGHT // 2)))

        # 7. Camada de fade da transição de sala
        if transition_alpha > 0:
            fade_surface.set_alpha(int(transition_alpha))
            screen.blit(fade_surface, (0, 0))

        pygame.display.flip()


if __name__ == "__main__":
    main()