import math
import random
import sys
import pygame

pygame.init()

WIDTH, HEIGHT = 1100, 720
FPS = 60
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
pygame.display.set_caption("2D FOOTBALL | Enhanced Edition")
CLOCK = pygame.time.Clock()

# Visual theme
BG = (9, 18, 25)
GRASS_1 = (24, 112, 76)
GRASS_2 = (21, 103, 70)
LINE = (226, 241, 230)
WHITE = (248, 250, 247)
DARK = (12, 25, 31)
BLUE = (54, 153, 238)
BLUE_DARK = (25, 89, 157)
ORANGE = (255, 164, 77)
LIME = (170, 255, 115)
MUTED = (164, 185, 188)
RED = (255, 94, 103)

FONT = pygame.font.Font(None, 30)
SMALL = pygame.font.Font(None, 22)
BIG = pygame.font.Font(None, 76)
TITLE = pygame.font.Font(None, 96)


def clamp(value, low, high):
    return max(low, min(high, value))


def text(surface, value, font, color, center):
    image = font.render(str(value), True, color)
    surface.blit(image, image.get_rect(center=center))


class Particle:
    def __init__(self, x, y, color):
        angle = random.uniform(0, math.tau)
        speed = random.uniform(70, 260)
        self.x, self.y = x, y
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.life = random.uniform(0.35, 0.8)
        self.max_life = self.life
        self.color = color
        self.radius = random.randint(2, 5)

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= 0.985 ** (dt * 60)
        self.vy *= 0.985 ** (dt * 60)
        self.life -= dt

    def draw(self, surface):
        if self.life > 0:
            radius = max(1, int(self.radius * self.life / self.max_life))
            pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), radius)


class Ball:
    def __init__(self):
        self.radius = 13
        self.reset(0, 0)

    def reset(self, x, y):
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0
        self.last_touch = "player"

    def update(self, dt, field, goal, keeper, game):
        if game.scored_pause > 0:
            return

        self.x += self.vx * dt
        self.y += self.vy * dt

        # Rolling resistance, independent of frame rate.
        drag = 0.985 ** (dt * 60)
        self.vx *= drag
        self.vy *= drag
        if abs(self.vx) < 7:
            self.vx = 0.0
        if abs(self.vy) < 7:
            self.vy = 0.0

        # Pitch boundaries.
        if self.y - self.radius < field.top:
            self.y = field.top + self.radius
            self.vy = abs(self.vy) * 0.72
        elif self.y + self.radius > field.bottom:
            self.y = field.bottom - self.radius
            self.vy = -abs(self.vy) * 0.72

        # Left boundary is a normal side wall.
        if self.x - self.radius < field.left:
            self.x = field.left + self.radius
            self.vx = abs(self.vx) * 0.72

        # Goal mouth is open; outside it the right boundary rebounds.
        in_mouth = goal.top + 8 < self.y < goal.bottom - 8
        if self.x + self.radius >= field.right and not in_mouth:
            self.x = field.right - self.radius
            self.vx = -abs(self.vx) * 0.72

        # Keeper collision: circle vs keeper rectangle, with a stable push-out.
        keeper_rect = keeper.rect()
        nearest_x = clamp(self.x, keeper_rect.left, keeper_rect.right)
        nearest_y = clamp(self.y, keeper_rect.top, keeper_rect.bottom)
        dx, dy = self.x - nearest_x, self.y - nearest_y
        distance_sq = dx * dx + dy * dy
        if distance_sq < self.radius * self.radius and self.vx > 0:
            distance = max(0.001, math.sqrt(distance_sq))
            nx, ny = dx / distance, dy / distance
            self.x = nearest_x + nx * (self.radius + 1)
            self.y = nearest_y + ny * (self.radius + 1)
            dot = self.vx * nx + self.vy * ny
            if dot > 0:
                self.vx -= 1.65 * dot * nx
                self.vy -= 1.65 * dot * ny
            self.vx = min(self.vx, -210)
            keeper.flash = 0.18
            game.on_save()

        # Goal is counted only after crossing the goal line inside the posts.
        if self.x - self.radius > field.right and in_mouth:
            game.on_goal()

        # Keep stray balls from remaining outside the visible pitch.
        if self.x > field.right + 100 or self.x < field.left - 30:
            game.reset_ball()

    def draw(self, surface):
        x, y = int(self.x), int(self.y)
        pygame.draw.ellipse(surface, (7, 30, 20), (x - 13, y + 9, 27, 9))
        pygame.draw.circle(surface, (250, 251, 246), (x, y), self.radius)
        pygame.draw.circle(surface, (26, 39, 42), (x, y), self.radius, 2)
        for angle in (0, 2.1, 4.2):
            px = int(x + math.cos(angle) * 6)
            py = int(y + math.sin(angle) * 6)
            pygame.draw.circle(surface, (35, 48, 50), (px, py), 3)


class Player:
    def __init__(self):
        self.radius = 22
        self.speed = 285
        self.x = 0.0
        self.y = 0.0
        self.facing = pygame.Vector2(1, 0)
        self.kick_cooldown = 0.0

    def reset(self, x, y):
        self.x, self.y = float(x), float(y)
        self.facing.update(1, 0)
        self.kick_cooldown = 0.0

    def update(self, dt, keys, field):
        direction = pygame.Vector2(0, 0)
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            direction.x -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            direction.x += 1
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            direction.y -= 1
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            direction.y += 1

        if direction.length_squared() > 0:
            direction = direction.normalize()
            self.facing = direction
            self.x += direction.x * self.speed * dt
            self.y += direction.y * self.speed * dt

        self.x = clamp(self.x, field.left + self.radius, field.right - self.radius - 35)
        self.y = clamp(self.y, field.top + self.radius, field.bottom - self.radius)
        self.kick_cooldown = max(0.0, self.kick_cooldown - dt)

    def draw(self, surface):
        x, y = int(self.x), int(self.y)
        pygame.draw.ellipse(surface, (8, 35, 26), (x - 23, y + 18, 47, 13))
        pygame.draw.circle(surface, BLUE_DARK, (x, y + 2), self.radius + 2)
        pygame.draw.circle(surface, BLUE, (x, y), self.radius)
        pygame.draw.circle(surface, (231, 187, 150), (x, y - 24), 11)
        pygame.draw.arc(surface, WHITE, (x - 11, y - 34, 22, 17), math.pi, math.tau, 4)
        pygame.draw.line(surface, WHITE, (x - 11, y - 2), (x + 11, y - 2), 3)
        pygame.draw.line(surface, WHITE, (x, y - 12), (x, y + 12), 3)
        end = (int(x + self.facing.x * 31), int(y + self.facing.y * 31))
        pygame.draw.line(surface, LIME, (x, y), end, 3)


class Goalkeeper:
    def __init__(self):
        self.x = 0
        self.y = 0.0
        self.width = 34
        self.height = 88
        self.speed = 250
        self.flash = 0.0
        self.reaction = 0.0

    def reset(self, goal):
        self.x = goal.left - 22
        self.y = float(goal.centery)
        self.reaction = 0.0
        self.flash = 0.0

    def rect(self):
        return pygame.Rect(int(self.x - self.width / 2),
                           int(self.y - self.height / 2),
                           self.width, self.height)

    def update(self, dt, ball, goal):
        self.flash = max(0.0, self.flash - dt)
        self.reaction = max(0.0, self.reaction - dt)
        if ball.vx > 40 and ball.x > goal.left - 260 and self.reaction == 0:
            self.target_y = clamp(ball.y + ball.vy * 0.18,
                                  goal.top + self.height / 2,
                                  goal.bottom - self.height / 2)
            self.reaction = 0.10
        elif not hasattr(self, "target_y"):
            self.target_y = goal.centery

        # Gradually return toward the centre when the ball is not threatening.
        if ball.x < goal.left - 260:
            self.target_y += (goal.centery - self.target_y) * min(1, dt * 2.2)

        delta = self.target_y - self.y
        self.y += clamp(delta, -self.speed * dt, self.speed * dt)
        self.y = clamp(self.y, goal.top + self.height / 2,
                       goal.bottom - self.height / 2)

    def draw(self, surface):
        rect = self.rect()
        color = ORANGE if self.flash > 0 else (227, 185, 54)
        pygame.draw.ellipse(surface, (8, 34, 25),
                            (rect.left - 8, rect.bottom - 2, rect.width + 16, 13))
        pygame.draw.rect(surface, color, rect, border_radius=12)
        pygame.draw.circle(surface, (225, 180, 142),
                           (int(self.x), int(self.y - 53)), 12)
        pygame.draw.circle(surface, WHITE, (rect.left - 2, rect.centery - 17), 8)
        pygame.draw.circle(surface, WHITE, (rect.right + 2, rect.centery - 17), 8)
        pygame.draw.line(surface, WHITE, (rect.left, rect.centery - 17),
                         (rect.left - 10, rect.centery - 5), 5)
        pygame.draw.line(surface, WHITE, (rect.right, rect.centery - 17),
                         (rect.right + 10, rect.centery - 5), 5)


class Game:
    def __init__(self):
        self.state = "menu"
        self.score = 0
        self.saves = 0
        self.shots = 0
        self.power = 0.0
        self.charging = False
        self.scored_pause = 0.0
        self.message = "MOVE, LINE UP YOUR SHOT, AND SCORE"
        self.message_time = 2.0
        self.particles = []
        self.create_objects()

    def field(self):
        width, height = SCREEN.get_size()
        return pygame.Rect(34, 112, width - 68, height - 154)

    def goal(self):
        field = self.field()
        return pygame.Rect(field.right - 8, field.centery - 100, 92, 200)

    def create_objects(self):
        field = self.field()
        self.player = Player()
        self.player.reset(field.left + 125, field.centery)
        self.ball = Ball()
        self.ball.reset(field.left + 190, field.centery)
        self.keeper = Goalkeeper()
        self.keeper.reset(self.goal())

    def reset_ball(self):
        field = self.field()
        self.ball.reset(field.left + 190, field.centery)
        self.player.reset(field.left + 125, field.centery)
        self.keeper.reset(self.goal())
        self.power = 0
        self.charging = False

    def start(self):
        self.score = self.saves = self.shots = 0
        self.state = "playing"
        self.reset_ball()
        self.message = "GET THE BALL AND TAKE YOUR SHOT"
        self.message_time = 2.0

    def try_kick(self):
        if self.state != "playing" or self.ball.vx != 0 or self.ball.vy != 0:
            return
        dx = self.ball.x - self.player.x
        dy = self.ball.y - self.player.y
        distance = math.hypot(dx, dy)
        if distance > self.player.radius + self.ball.radius + 24:
            self.message = "MOVE CLOSER TO THE BALL"
            self.message_time = 0.8
            return

        # Aim follows the player's facing direction; a small forward bias rewards positioning.
        direction = pygame.Vector2(self.player.facing)
        if direction.length_squared() == 0:
            direction.update(1, 0)
        power = clamp(self.power / 100, 0.12, 1.0)
        speed = 390 + 590 * power
        self.ball.vx = direction.x * speed
        self.ball.vy = direction.y * speed
        self.ball.last_touch = "player"
        self.ball.x += direction.x * 5
        self.ball.y += direction.y * 5
        self.player.kick_cooldown = 0.24
        self.shots += 1
        self.power = 0
        self.charging = False
        self.message = "SHOT!"
        self.message_time = 0.55

    def on_goal(self):
        self.score += 1
        self.scored_pause = 1.25
        self.ball.vx = self.ball.vy = 0
        self.message = "GOAL!  WHAT A FINISH!"
        self.message_time = 1.2
        self.burst(self.ball.x, self.ball.y, LIME, 55)

    def on_save(self):
        self.saves += 1
        self.message = "GREAT SAVE!"
        self.message_time = 1.0
        self.burst(self.keeper.x, self.keeper.y, ORANGE, 22)

    def burst(self, x, y, color, count):
        for _ in range(count):
            self.particles.append(Particle(x, y, color))

    def update(self, dt):
        self.message_time = max(0, self.message_time - dt)
        goal_pause_was_active = self.scored_pause > 0
        if goal_pause_was_active:
            self.scored_pause = max(0.0, self.scored_pause - dt)
            if self.scored_pause == 0:
                self.reset_ball()
                self.message = "READY FOR THE NEXT ATTACK"
                self.message_time = 1.2
        if self.state == "playing":
            keys = pygame.key.get_pressed()
            field = self.field()
            self.player.update(dt, keys, field)
            if self.charging:
                self.power = min(100, self.power + 95 * dt)

            # Player-ball contact is a gentle physical nudge, not an automatic kick.
            dx = self.ball.x - self.player.x
            dy = self.ball.y - self.player.y
            distance = math.hypot(dx, dy)
            minimum = self.player.radius + self.ball.radius
            if 0 < distance < minimum and not self.charging:
                nx, ny = dx / distance, dy / distance
                overlap = minimum - distance
                self.ball.x += nx * overlap
                self.ball.y += ny * overlap
                self.ball.vx += nx * 75
                self.ball.vy += ny * 75

            if not goal_pause_was_active:
                self.keeper.update(dt, self.ball, self.goal())
                self.ball.update(dt, field, self.goal(), self.keeper, self)

        for particle in self.particles:
            particle.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]

    def draw_field(self, surface):
        surface.fill(BG)
        field = self.field()
        pygame.draw.rect(surface, (4, 12, 17), field.inflate(14, 14), border_radius=18)
        stripe_width = max(1, field.width // 12)
        for i in range(12):
            stripe = pygame.Rect(field.left + i * stripe_width, field.top,
                                 stripe_width + 1, field.height)
            pygame.draw.rect(surface, GRASS_1 if i % 2 == 0 else GRASS_2, stripe)
        pygame.draw.rect(surface, LINE, field, 3, border_radius=4)
        pygame.draw.line(surface, LINE, (field.centerx, field.top),
                         (field.centerx, field.bottom), 2)
        pygame.draw.circle(surface, LINE, field.center, 78, 2)
        pygame.draw.circle(surface, LINE, field.center, 4)
        box = pygame.Rect(field.right - 210, field.centery - 155, 210, 310)
        pygame.draw.rect(surface, LINE, box, 2)
        six = pygame.Rect(field.right - 92, field.centery - 88, 92, 176)
        pygame.draw.rect(surface, LINE, six, 2)
        pygame.draw.circle(surface, LINE, (field.right - 145, field.centery), 4)

        goal = self.goal()
        pygame.draw.rect(surface, (205, 225, 220), goal, 2)
        for x in range(goal.left + 12, goal.right, 14):
            pygame.draw.line(surface, (125, 166, 151), (x, goal.top), (x, goal.bottom), 1)
        for y in range(goal.top + 12, goal.bottom, 14):
            pygame.draw.line(surface, (125, 166, 151), (goal.left, y), (goal.right, y), 1)
        pygame.draw.line(surface, WHITE, (goal.left, goal.top),
                         (goal.left, goal.bottom), 7)
        pygame.draw.line(surface, WHITE, (goal.left, goal.top),
                         (goal.right, goal.top), 7)
        pygame.draw.line(surface, WHITE, (goal.left, goal.bottom),
                         (goal.right, goal.bottom), 7)

    def draw_hud(self, surface):
        width, _ = surface.get_size()
        pygame.draw.rect(surface, (15, 32, 42), (24, 18, width - 48, 76),
                         border_radius=15)
        text(surface, "2D FOOTBALL", pygame.font.Font(None, 42), LIME, (145, 55))
        text(surface, "GOALS", SMALL, MUTED, (width * 0.43, 38))
        text(surface, self.score, FONT, WHITE, (width * 0.43, 65))
        text(surface, "SAVES", SMALL, MUTED, (width * 0.56, 38))
        text(surface, self.saves, FONT, ORANGE, (width * 0.56, 65))
        text(surface, "SHOTS", SMALL, MUTED, (width * 0.69, 38))
        text(surface, self.shots, FONT, WHITE, (width * 0.69, 65))
        text(surface, "P  PAUSE", SMALL, MUTED, (width - 105, 55))

    def draw_power(self, surface):
        if not self.charging:
            return
        height = surface.get_height()
        x, y, width, bar_height = 34, height - 28, 230, 9
        pygame.draw.rect(surface, (55, 77, 78), (x, y, width, bar_height), border_radius=5)
        pygame.draw.rect(surface, LIME, (x, y, int(width * self.power / 100),
                                         bar_height), border_radius=5)
        text(surface, "SHOT POWER  " + str(int(self.power)) + "%",
             SMALL, WHITE, (x + 105, y - 13))

    def draw(self, surface):
        self.draw_field(surface)
        self.draw_hud(surface)
        self.keeper.draw(surface)
        self.player.draw(surface)
        self.ball.draw(surface)
        for particle in self.particles:
            particle.draw(surface)
        self.draw_power(surface)

        width, height = surface.get_size()
        if self.message_time > 0 and self.state == "playing":
            text(surface, self.message, FONT, LIME, (width // 2, 124))

        if self.state == "menu":
            overlay = pygame.Surface((width, height), pygame.SRCALPHA)
            overlay.fill((4, 12, 18, 205))
            surface.blit(overlay, (0, 0))
            text(surface, "2D FOOTBALL", TITLE, LIME, (width // 2, height // 2 - 100))
            text(surface, "CONTROL THE PLAYER. MASTER THE BALL. BEAT THE KEEPER.",
                 FONT, WHITE, (width // 2, height // 2 - 35))
            text(surface, "PRESS ENTER TO PLAY", BIG, WHITE, (width // 2, height // 2 + 45))
            text(surface, "WASD / ARROWS: MOVE     HOLD SPACE: CHARGE     RELEASE: KICK     P: PAUSE",
                 SMALL, MUTED, (width // 2, height // 2 + 105))
        elif self.state == "paused":
            overlay = pygame.Surface((width, height), pygame.SRCALPHA)
            overlay.fill((4, 12, 18, 190))
            surface.blit(overlay, (0, 0))
            text(surface, "PAUSED", TITLE, WHITE, (width // 2, height // 2 - 25))
            text(surface, "PRESS P TO RESUME  •  ESC FOR MENU",
                 FONT, MUTED, (width // 2, height // 2 + 42))


def main():
    global SCREEN
    game = Game()
    running = True
    while running:
        dt = min(CLOCK.tick(FPS) / 1000.0, 0.033)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.VIDEORESIZE:
                SCREEN = pygame.display.set_mode((max(820, event.w),
                                                  max(560, event.h)), pygame.RESIZABLE)
                game.reset_ball()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if game.state == "playing" or game.state == "paused":
                        game.state = "menu"
                        game.charging = False
                    else:
                        running = False
                elif event.key == pygame.K_RETURN and game.state == "menu":
                    game.start()
                elif event.key == pygame.K_p:
                    if game.state == "playing":
                        game.state = "paused"
                        game.charging = False
                    elif game.state == "paused":
                        game.state = "playing"
                elif event.key == pygame.K_SPACE and game.state == "playing":
                    if math.hypot(game.ball.x - game.player.x,
                                  game.ball.y - game.player.y) <= 65:
                        game.charging = True
                        game.power = 0
                elif event.key == pygame.K_r and game.state == "playing":
                    game.reset_ball()
            elif event.type == pygame.KEYUP:
                if event.key == pygame.K_SPACE and game.charging:
                    game.try_kick()

        if game.state == "playing":
            game.update(dt)
        else:
            for particle in game.particles:
                particle.update(dt)
            game.particles = [p for p in game.particles if p.life > 0]

        game.draw(SCREEN)
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
