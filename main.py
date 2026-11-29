import math
import random
import sys
import pygame

# Neon Pitch - a redesigned 2D penalty football game
pygame.init()

WIDTH, HEIGHT = 1100, 720
FPS = 60
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
pygame.display.set_caption("NEON PITCH | Football Challenge")
CLOCK = pygame.time.Clock()

# Palette
BG = (10, 18, 27)
PANEL = (17, 31, 43)
WHITE = (242, 248, 250)
MUTED = (151, 174, 184)
LIME = (159, 255, 94)
CYAN = (70, 218, 235)
ORANGE = (255, 157, 75)
RED = (255, 91, 105)
FIELD_A = (22, 112, 75)
FIELD_B = (19, 101, 68)

FONT = pygame.font.Font(None, 30)
SMALL = pygame.font.Font(None, 22)
MEDIUM = pygame.font.Font(None, 48)
LARGE = pygame.font.Font(None, 92)

def clamp(value, low, high):
    return max(low, min(high, value))

def draw_text(surface, text, font, color, center):
    image = font.render(str(text), True, color)
    surface.blit(image, image.get_rect(center=center))

class Particle:
    def __init__(self, x, y, color):
        self.x, self.y = x, y
        angle = random.random() * math.tau
        speed = random.uniform(1.2, 5.2)
        self.vx, self.vy = math.cos(angle) * speed, math.sin(angle) * speed
        self.life = random.randint(24, 46)
        self.color = color
        self.radius = random.randint(2, 5)

    def update(self, dt):
        self.x += self.vx * dt * 60
        self.y += self.vy * dt * 60
        self.vy += 0.08 * dt * 60
        self.life -= dt * 60

    def draw(self, surface):
        if self.life > 0:
            pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)),
                               max(1, int(self.radius * self.life / 40)))

class Game:
    def __init__(self):
        self.state = "menu"
        self.reset_match()
        self.particles = []
        self.message = ""
        self.message_timer = 0
        self.shot_power = 0
        self.charging = False
        self.aim_x = WIDTH * 0.82
        self.aim_y = HEIGHT * 0.43
        self.shot_cooldown = 0
        self.elapsed = 0

    def reset_match(self):
        self.goals = 0
        self.saves = 0
        self.shots = 0
        self.rounds = 5
        self.round_number = 1
        self.ball_x, self.ball_y = WIDTH * 0.27, HEIGHT * 0.52
        self.ball_vx = self.ball_vy = 0.0
        self.ball_radius = 13
        self.keeper_y = HEIGHT * 0.48
        self.keeper_target = self.keeper_y
        self.keeper_speed = 300
        self.keeper_reaction = 0
        self.ball_in_motion = False
        self.result_timer = 0
        self.shot_resolved = False
        self.shot_power = 0
        self.charging = False

    def field_rect(self):
        w, h = SCREEN.get_size()
        return pygame.Rect(24, 110, w - 48, h - 145)

    def layout(self):
        field = self.field_rect()
        goal_x = field.right - 105
        goal_y = field.centery - 105
        return field, goal_x, goal_y, 210

    def start(self):
        self.reset_match()
        self.state = "playing"
        self.message = "FIVE SHOTS. MAKE THEM COUNT."
        self.message_timer = 2.0

    def reset_ball(self):
        field, _, _, _ = self.layout()
        self.ball_x = field.left + field.width * 0.25
        self.ball_y = field.centery
        self.ball_vx = self.ball_vy = 0
        self.ball_in_motion = False
        self.shot_resolved = False
        self.shot_power = 0
        self.charging = False
        self.keeper_y = field.centery
        self.keeper_target = self.keeper_y

    def shoot(self):
        if self.state != "playing" or self.ball_in_motion or self.shots >= self.rounds:
            return
        power = max(0.25, self.shot_power / 100)
        dx, dy = self.aim_x - self.ball_x, self.aim_y - self.ball_y
        length = max(1, math.hypot(dx, dy))
        speed = 560 + power * 520
        self.ball_vx = dx / length * speed
        self.ball_vy = dy / length * speed
        self.ball_in_motion = True
        self.shot_resolved = False
        self.shots += 1
        self.charging = False
        self.shot_power = 0

    def resolve_shot(self, scored):
        if self.shot_resolved:
            return
        self.shot_resolved = True
        self.ball_in_motion = False
        self.ball_vx = self.ball_vy = 0
        if scored:
            self.goals += 1
            self.message = random.choice(["TOP BINS!", "WHAT A FINISH!", "GOAL!"])
            color = LIME
        else:
            self.saves += 1
            self.message = random.choice(["SAVED!", "NOT THIS TIME!", "KEEPER WINS!"])
            color = ORANGE
        self.message_timer = 1.25
        for _ in range(38):
            self.particles.append(Particle(self.ball_x, self.ball_y, color))
        self.result_timer = 0.85

    def update(self, dt):
        self.elapsed += dt
        self.message_timer = max(0, self.message_timer - dt)
        self.shot_cooldown = max(0, self.shot_cooldown - dt)
        if self.state != "playing":
            for p in self.particles:
                p.update(dt)
            self.particles = [p for p in self.particles if p.life > 0]
            return

        if self.charging:
            self.shot_power = min(100, self.shot_power + 78 * dt)

        field, goal_x, goal_y, goal_h = self.layout()
        if self.ball_in_motion:
            # Stable, frame-rate independent ball movement and rolling drag.
            self.ball_x += self.ball_vx * dt
            self.ball_y += self.ball_vy * dt
            self.ball_vx *= 0.994 ** (dt * 60)
            self.ball_vy *= 0.994 ** (dt * 60)

            # Keeper tracks the projected shot with a reaction delay.
            if self.keeper_reaction <= 0:
                self.keeper_target = clamp(self.ball_y, goal_y + 35, goal_y + goal_h - 35)
                self.keeper_reaction = random.uniform(0.08, 0.20)
            else:
                self.keeper_reaction -= dt
            delta = self.keeper_target - self.keeper_y
            self.keeper_y += clamp(delta, -self.keeper_speed * dt, self.keeper_speed * dt)

            keeper_rect = pygame.Rect(goal_x - 24, int(self.keeper_y - 43), 32, 86)
            ball_rect = pygame.Rect(int(self.ball_x - 12), int(self.ball_y - 12), 24, 24)
            if keeper_rect.colliderect(ball_rect) and self.ball_vx > 0:
                self.resolve_shot(False)
            elif self.ball_x >= goal_x + 10:
                inside = goal_y + 10 < self.ball_y < goal_y + goal_h - 10
                self.resolve_shot(inside)
            elif self.ball_y < field.top + 12 or self.ball_y > field.bottom - 12:
                self.resolve_shot(False)
            elif self.ball_x > field.right + 20 or math.hypot(self.ball_vx, self.ball_vy) < 85:
                self.resolve_shot(False)

        if self.shot_resolved:
            self.result_timer -= dt
            if self.result_timer <= 0:
                if self.shots >= self.rounds:
                    self.state = "result"
                else:
                    self.reset_ball()

        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]

    def draw_field(self, surface):
        surface.fill(BG)
        field, goal_x, goal_y, goal_h = self.layout()
        pygame.draw.rect(surface, (5, 11, 17), field.inflate(12, 12), border_radius=18)
        stripe = field.width // 10
        for i in range(10):
            rect = pygame.Rect(field.left + i * stripe, field.top, stripe + 1, field.height)
            pygame.draw.rect(surface, FIELD_A if i % 2 == 0 else FIELD_B, rect)
        line = (207, 239, 224)
        pygame.draw.rect(surface, line, field, 3, border_radius=4)
        pygame.draw.line(surface, line, (field.centerx, field.top), (field.centerx, field.bottom), 2)
        pygame.draw.circle(surface, line, field.center, 75, 2)
        pygame.draw.circle(surface, line, field.center, 4)
        box = pygame.Rect(goal_x - 180, field.centery - 155, 180, 310)
        pygame.draw.rect(surface, line, box, 2)
        small_box = pygame.Rect(goal_x - 80, field.centery - 90, 80, 180)
        pygame.draw.rect(surface, line, small_box, 2)
        pygame.draw.circle(surface, line, (goal_x - 125, field.centery), 4)

        # Goal net and posts
        goal = pygame.Rect(goal_x, goal_y, 105, goal_h)
        pygame.draw.rect(surface, (215, 231, 235), goal, 3)
        for x in range(goal.left + 12, goal.right, 15):
            pygame.draw.line(surface, (130, 163, 165), (x, goal.top), (x, goal.bottom), 1)
        for y in range(goal.top + 12, goal.bottom, 15):
            pygame.draw.line(surface, (130, 163, 165), (goal.left, y), (goal.right, y), 1)
        pygame.draw.line(surface, WHITE, (goal.left, goal.top), (goal.left, goal.bottom), 7)
        pygame.draw.line(surface, WHITE, (goal.left, goal.top), (goal.right, goal.top), 7)
        pygame.draw.line(surface, WHITE, (goal.left, goal.bottom), (goal.right, goal.bottom), 7)

    def draw_keeper(self, surface):
        field, goal_x, _, _ = self.layout()
        x, y = goal_x - 31, int(self.keeper_y)
        pygame.draw.ellipse(surface, (8, 35, 28), (x - 7, y + 32, 55, 14))
        pygame.draw.rect(surface, (27, 68, 111), (x, y - 34, 30, 68), border_radius=12)
        pygame.draw.circle(surface, (226, 179, 139), (x + 15, y - 43), 12)
        pygame.draw.circle(surface, (245, 245, 245), (x - 2, y - 13), 8)
        pygame.draw.circle(surface, (245, 245, 245), (x + 32, y - 13), 8)
        pygame.draw.line(surface, (245, 245, 245), (x - 2, y - 13), (x - 11, y - 4), 5)
        pygame.draw.line(surface, (245, 245, 245), (x + 32, y - 13), (x + 41, y - 4), 5)

    def draw_ball(self, surface):
        x, y = int(self.ball_x), int(self.ball_y)
        pygame.draw.ellipse(surface, (8, 27, 19), (x - 13, y + 10, 27, 9))
        pygame.draw.circle(surface, (248, 250, 245), (x, y), self.ball_radius)
        pygame.draw.circle(surface, (30, 42, 48), (x, y), self.ball_radius, 2)
        for angle in (0, 2.1, 4.2):
            px = x + math.cos(angle) * 7
            py = y + math.sin(angle) * 7
            pygame.draw.circle(surface, (35, 45, 50), (int(px), int(py)), 4)

    def draw_hud(self, surface):
        w, _ = surface.get_size()
        pygame.draw.rect(surface, PANEL, (24, 18, w - 48, 76), border_radius=15)
        draw_text(surface, "NEON PITCH", MEDIUM, LIME, (145, 55))
        draw_text(surface, f"{self.goals}  GOALS", FONT, WHITE, (w * 0.43, 55))
        draw_text(surface, f"{self.saves}  SAVES", FONT, CYAN, (w * 0.58, 55))
        draw_text(surface, f"SHOT  {min(self.shots + (0 if self.ball_in_motion or self.shot_resolved else 1), self.rounds)}/{self.rounds}",
                  FONT, WHITE, (w - 125, 55))

    def draw_power(self, surface):
        if not self.charging:
            return
        w, h = surface.get_size()
        x, y, width, height = 35, h - 28, 240, 9
        pygame.draw.rect(surface, (50, 68, 73), (x, y, width, height), border_radius=5)
        pygame.draw.rect(surface, LIME, (x, y, int(width * self.shot_power / 100), height), border_radius=5)
        draw_text(surface, f"SHOT POWER  {int(self.shot_power)}%", SMALL, WHITE, (x + 110, y - 15))

    def draw(self, surface):
        self.draw_field(surface)
        self.draw_hud(surface)
        self.draw_keeper(surface)
        self.draw_ball(surface)
        for p in self.particles:
            p.draw(surface)
        self.draw_power(surface)

        if self.state == "menu":
            overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            overlay.fill((3, 10, 16, 185))
            surface.blit(overlay, (0, 0))
            w, h = surface.get_size()
            draw_text(surface, "NEON PITCH", LARGE, LIME, (w // 2, h // 2 - 100))
            draw_text(surface, "A NEW KIND OF PENALTY CHALLENGE", FONT, WHITE, (w // 2, h // 2 - 42))
            draw_text(surface, "Press ENTER to play", MEDIUM, WHITE, (w // 2, h // 2 + 42))
            draw_text(surface, "WASD / ARROWS: MOVE AIM     HOLD SPACE: CHARGE     RELEASE: SHOOT",
                      SMALL, MUTED, (w // 2, h // 2 + 100))
        elif self.state == "playing":
            if self.message_timer > 0:
                draw_text(surface, self.message, MEDIUM, LIME, (surface.get_width() // 2, 125))
            if not self.ball_in_motion:
                pygame.draw.line(surface, (245, 255, 210), (self.ball_x, self.ball_y),
                                 (self.aim_x, self.aim_y), 2)
                pygame.draw.circle(surface, LIME, (int(self.aim_x), int(self.aim_y)), 7, 2)
                draw_text(surface, "AIM", SMALL, WHITE, (self.aim_x, self.aim_y - 19))
                draw_text(surface, "HOLD SPACE TO CHARGE • RELEASE TO SHOOT",
                          SMALL, WHITE, (surface.get_width() // 2, surface.get_height() - 17))
        elif self.state == "result":
            overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            overlay.fill((3, 10, 16, 205))
            surface.blit(overlay, (0, 0))
            w, h = surface.get_size()
            draw_text(surface, "FULL TIME", LARGE, LIME, (w // 2, h // 2 - 90))
            draw_text(surface, f"{self.goals} GOALS  •  {self.saves} SAVES", MEDIUM, WHITE, (w // 2, h // 2 - 15))
            draw_text(surface, "Press ENTER to play again  •  ESC to quit", FONT, MUTED, (w // 2, h // 2 + 65))

def main():
    global SCREEN
    game = Game()
    running = True
    while running:
        dt = min(CLOCK.tick(FPS) / 1000.0, 0.04)
        w, h = SCREEN.get_size()
        field, goal_x, goal_y, goal_h = game.layout()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.VIDEORESIZE:
                SCREEN = pygame.display.set_mode((max(800, event.w), max(560, event.h)), pygame.RESIZABLE)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if game.state == "playing":
                        game.state = "menu"
                        game.charging = False
                    else:
                        running = False
                elif event.key == pygame.K_RETURN and game.state in ("menu", "result"):
                    game.start()
                elif event.key == pygame.K_SPACE and game.state == "playing" and not game.ball_in_motion:
                    game.charging = True
                    game.shot_power = 0
                elif event.key == pygame.K_r and game.state == "playing":
                    game.reset_ball()
            elif event.type == pygame.KEYUP:
                if event.key == pygame.K_SPACE and game.charging:
                    game.shoot()

        keys = pygame.key.get_pressed()
        if game.state == "playing" and not game.ball_in_motion:
            aim_speed = 420 * dt
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                game.aim_x -= aim_speed
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                game.aim_x += aim_speed
            if keys[pygame.K_UP] or keys[pygame.K_w]:
                game.aim_y -= aim_speed
            if keys[pygame.K_DOWN] or keys[pygame.K_s]:
                game.aim_y += aim_speed
            game.aim_x = clamp(game.aim_x, goal_x + 5, field.right - 5)
            game.aim_y = clamp(game.aim_y, goal_y + 8, goal_y + goal_h - 8)

        game.update(dt)
        game.draw(SCREEN)
        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
