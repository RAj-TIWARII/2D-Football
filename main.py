import pygame
import math
import random
import os

# Initialize Pygame
pygame.init()

# Constants
WIDTH, HEIGHT = 1000, 700
FPS = 60
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (34, 139, 34)
BLUE = (0, 100, 200)
RED = (220, 20, 20)
YELLOW = (255, 255, 0)
GRAY = (128, 128, 128)
BROWN = (139, 69, 19)
GOLD = (255, 215, 0)
ORANGE = (255, 165, 0)
PURPLE = (128, 0, 128)
PINK = (255, 192, 203)
GOALKEEPER_COLOR = (255, 100, 0)  # Orange for goalkeeper

class Particle:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vx = random.uniform(-8, 8)
        self.vy = random.uniform(-12, -3)
        self.color = random.choice([RED, YELLOW, BLUE, GREEN, ORANGE, PURPLE, PINK])
        self.size = random.randint(3, 8)
        self.life = 60
        self.gravity = 0.3
        
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += self.gravity
        self.life -= 1
        self.size = max(1, self.size - 0.1)
        
    def draw(self, screen):
        if self.life > 0:
            pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), int(self.size))

class Ball:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vx = 0
        self.vy = 0
        self.radius = 15
        self.friction = 0.98
        self.bounce = 0.7
        
        # Try to load ball image, fallback to circle if not found
        try:
            self.image = pygame.image.load("ball.png").convert_alpha()
            self.image = pygame.transform.scale(self.image, (self.radius * 2, self.radius * 2))
            self.has_image = True
        except:
            self.has_image = False
            print("ball.png not found - using default circle")
    
    def get_rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius, 
                          self.radius * 2, self.radius * 2)
        
    def update(self, goal, goalkeeper):
        # Apply friction
        self.vx *= self.friction
        self.vy *= self.friction
        
        # Update position
        self.x += self.vx
        self.y += self.vy
        
        # Bounce off top and bottom walls
        if self.y - self.radius <= 0:
            self.vy *= -self.bounce
            self.y = self.radius
        elif self.y + self.radius >= HEIGHT:
            self.vy *= -self.bounce
            self.y = HEIGHT - self.radius
            
        # Bounce off left wall
        if self.x - self.radius <= 0:
            self.vx *= -self.bounce
            self.x = self.radius
        
        # Check collision with goalkeeper
        if goalkeeper.check_collision(self):
            goalkeeper.handle_ball_collision(self)
            
        # Check collision with goal posts and back wall
        if self.x + self.radius >= goal.x:
            # Check if ball hits the goal posts (top or bottom)
            if (self.y <= goal.y or self.y >= goal.y + goal.height):
                # Hit goal post
                if self.x + self.radius >= WIDTH:
                    self.vx *= -self.bounce
                    self.x = WIDTH - self.radius
            else:
                # Ball is in goal area - check if it hits the back wall
                if self.x + self.radius >= WIDTH:
                    self.vx *= -self.bounce
                    self.x = WIDTH - self.radius
    
    def draw(self, screen):
        if self.has_image:
            # Draw ball image centered on position
            rect = self.image.get_rect(center=(int(self.x), int(self.y)))
            screen.blit(self.image, rect)
        else:
            # Fallback to circle with soccer ball pattern
            pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), self.radius)
            pygame.draw.circle(screen, BLACK, (int(self.x), int(self.y)), self.radius, 2)
            # Add soccer ball lines
            pygame.draw.line(screen, BLACK, (int(self.x - self.radius//2), int(self.y)), 
                           (int(self.x + self.radius//2), int(self.y)), 2)
            pygame.draw.arc(screen, BLACK, (int(self.x - self.radius), int(self.y - self.radius), 
                          self.radius * 2, self.radius * 2), 0, math.pi, 2)

class Player:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = 150  # Increased from 30
        self.height = 65  # Increased from 40
        self.speed = 3
        
        # Try to load player image, fallback to rectangle if not found
        try:
            self.image = pygame.image.load("player.png").convert_alpha()
            self.image = pygame.transform.scale(self.image, (self.width, self.height))
            self.has_image = True
        except:
            self.has_image = False
            print("player.png not found - using default rectangle")
        
    def update(self, keys):
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.x -= self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.x += self.speed
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.y -= self.speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.y += self.speed
            
        # Keep player on screen
        self.x = max(0, min(WIDTH - self.width, self.x))
        self.y = max(0, min(HEIGHT - self.height, self.y))
    
    def get_rect(self):
        return pygame.Rect(self.x, self.y, self.width, self.height)
    
    def draw(self, screen):
        if self.has_image:
            screen.blit(self.image, (self.x, self.y))
        else:
            # Fallback to rectangle with more detail
            pygame.draw.rect(screen, BLUE, (self.x, self.y, self.width, self.height))
            pygame.draw.circle(screen, BLUE, (int(self.x + self.width//2), int(self.y + 5)), 8)
            # Add jersey number
            font = pygame.font.Font(None, 20)
            number = font.render("10", True, WHITE)
            screen.blit(number, (self.x + 8, self.y + 15))

class Goalkeeper:
    def __init__(self, goal):
        self.goal = goal
        self.width = 170  # Increased from 25
        self.height = 90  # Increased from 35
        self.speed = 3.5
        self.reaction_distance = 150
        
        # Position goalkeeper in front of goal
        self.x = goal.x - self.width - 5
        self.y = goal.y + goal.height // 2 - self.height // 2
        self.target_y = self.y
        
        # Goalkeeper stats
        self.dive_cooldown = 0
        self.is_diving = False
        self.dive_direction = 0
        self.dive_speed = 8
        self.dive_timer = 0
        
        # Try to load goalkeeper image
        try:
            self.image = pygame.image.load("goalkeeper.png").convert_alpha()
            self.image = pygame.transform.scale(self.image, (self.width, self.height))
            self.has_image = True
        except:
            self.has_image = False
            print("goalkeeper.png not found - using default shape")
    
    def update(self, ball):
        self.dive_cooldown = max(0, self.dive_cooldown - 1)
        
        if self.is_diving:
            # Handle diving animation
            self.dive_timer += 1
            if self.dive_direction == 1:  # Diving down
                self.y += self.dive_speed
            elif self.dive_direction == -1:  # Diving up
                self.y -= self.dive_speed
                
            # End dive after some time
            if self.dive_timer > 15:
                self.is_diving = False
                self.dive_timer = 0
        else:
            # Normal goalkeeper AI
            ball_distance = math.sqrt((ball.x - self.x)**2 + (ball.y - self.y)**2)
            
            # React to ball if it's close and moving toward goal
            if ball_distance < self.reaction_distance and ball.vx > 2:
                # Predict where ball will be
                if ball.y < self.y + self.height // 2 - 10:
                    self.target_y = max(self.goal.y, self.target_y - self.speed)
                elif ball.y > self.y + self.height // 2 + 10:
                    self.target_y = min(self.goal.y + self.goal.height - self.height, self.target_y + self.speed)
                
                # Decide whether to dive
                if ball_distance < 80 and self.dive_cooldown == 0 and abs(ball.vx) > 5:
                    self.is_diving = True
                    self.dive_cooldown = 90  # Cooldown before next dive
                    if ball.y < self.y + self.height // 2:
                        self.dive_direction = -1  # Dive up
                    else:
                        self.dive_direction = 1   # Dive down
            else:
                # Return to center position when ball is far
                center_y = self.goal.y + self.goal.height // 2 - self.height // 2
                if abs(self.target_y - center_y) > 5:
                    if self.target_y > center_y:
                        self.target_y -= self.speed * 0.5
                    else:
                        self.target_y += self.speed * 0.5
            
            # Move toward target position
            if abs(self.y - self.target_y) > 2:
                if self.y < self.target_y:
                    self.y += self.speed
                else:
                    self.y -= self.speed
        
        # Keep goalkeeper within goal area
        self.y = max(self.goal.y, min(self.goal.y + self.goal.height - self.height, self.y))
    
    def check_collision(self, ball):
        # Check if ball collides with goalkeeper
        keeper_rect = pygame.Rect(self.x, self.y, self.width, self.height)
        ball_rect = ball.get_rect()
        return keeper_rect.colliderect(ball_rect)
    
    def handle_ball_collision(self, ball):
        # Goalkeeper blocks/deflects the ball
        if self.is_diving:
            # Stronger deflection when diving
            deflection_power = 8
        else:
            deflection_power = 5
            
        # Calculate deflection direction (away from goal)
        dx = ball.x - (self.x + self.width // 2)
        dy = ball.y - (self.y + self.height // 2)
        distance = math.sqrt(dx**2 + dy**2)
        
        if distance > 0:
            # Normalize and apply deflection
            dx /= distance
            dy /= distance
            
            # Add some randomness to goalkeeper saves
            angle_variation = random.uniform(-0.5, 0.5)
            cos_var = math.cos(angle_variation)
            sin_var = math.sin(angle_variation)
            
            new_dx = dx * cos_var - dy * sin_var
            new_dy = dx * sin_var + dy * cos_var
            
            ball.vx = new_dx * deflection_power
            ball.vy = new_dy * deflection_power
            
            # Push ball away from goalkeeper
            ball.x = self.x + self.width // 2 + new_dx * (ball.radius + 20)
            ball.y = self.y + self.height // 2 + new_dy * (ball.radius + 20)
    
    def get_rect(self):
        return pygame.Rect(self.x, self.y, self.width, self.height)
    
    def draw(self, screen):
        if self.has_image:
            screen.blit(self.image, (self.x, self.y))
        else:
            # Fallback goalkeeper design
            if self.is_diving:
                # Draw diving goalkeeper (rotated)
                points = [
                    (self.x, self.y + self.height),
                    (self.x + self.width, self.y + self.height // 2),
                    (self.x + self.width, self.y),
                    (self.x, self.y + self.height // 3)
                ]
                pygame.draw.polygon(screen, GOALKEEPER_COLOR, points)
            else:
                # Normal standing goalkeeper
                pygame.draw.rect(screen, GOALKEEPER_COLOR, (self.x, self.y, self.width, self.height))
                pygame.draw.circle(screen, GOALKEEPER_COLOR, (int(self.x + self.width//2), int(self.y + 5)), 8)
                
            # Add goalkeeper gloves
            glove_size = 6
            pygame.draw.circle(screen, YELLOW, (int(self.x - 2), int(self.y + 15)), glove_size)
            pygame.draw.circle(screen, YELLOW, (int(self.x + self.width + 2), int(self.y + 15)), glove_size)

class Goal:
    def __init__(self):
        self.width = 150
        self.height = 120
        self.x = WIDTH - self.width - 20
        self.y = HEIGHT // 2 - self.height // 2
        self.post_width = 8
        self.net_squares = 8
        
    def check_goal(self, ball):
        # Check if ball is inside the goal area (between the posts)
        if (self.x < ball.x < self.x + self.width and 
            self.y < ball.y < self.y + self.height):
            return True
        return False
    
    def draw(self, screen):
        # Draw goal posts (white)
        pygame.draw.rect(screen, WHITE, (self.x, self.y - self.post_width, self.post_width, self.height + self.post_width * 2))
        pygame.draw.rect(screen, WHITE, (self.x + self.width - self.post_width, self.y - self.post_width, self.post_width, self.height + self.post_width * 2))
        pygame.draw.rect(screen, WHITE, (self.x, self.y - self.post_width, self.width, self.post_width))
        
        # Draw net pattern
        net_color = (200, 200, 200)
        square_width = self.width // self.net_squares
        square_height = self.height // self.net_squares
        
        for i in range(self.net_squares + 1):
            # Vertical lines
            x = self.x + i * square_width
            pygame.draw.line(screen, net_color, (x, self.y), (x, self.y + self.height), 1)
            
        for i in range(self.net_squares + 1):
            # Horizontal lines
            y = self.y + i * square_height
            pygame.draw.line(screen, net_color, (self.x, y), (self.x + self.width, y), 1)
        
        # Add goal post shadows for depth
        shadow_color = (100, 100, 100)
        pygame.draw.rect(screen, shadow_color, (self.x + 3, self.y - self.post_width + 3, self.post_width, self.height + self.post_width * 2))
        pygame.draw.rect(screen, shadow_color, (self.x + self.width - self.post_width + 3, self.y - self.post_width + 3, self.post_width, self.height + self.post_width * 2))

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("2D Football Goal Game with Goalkeeper")
        self.clock = pygame.time.Clock()
        
        self.player = Player(100, HEIGHT // 2)
        self.ball = Ball(200, HEIGHT // 2)
        self.goal = Goal()
        self.goalkeeper = Goalkeeper(self.goal)
        
        self.score = 0
        self.saves = 0
        self.power = 0
        self.charging = False
        self.font = pygame.font.Font(None, 36)
        self.big_font = pygame.font.Font(None, 96)
        self.medium_font = pygame.font.Font(None, 48)
        
        self.goal_timer = 0
        self.show_goal_message = False
        self.show_save_message = False
        self.save_timer = 0
        self.particles = []
        
        # Track ball state for save detection
        self.prev_ball_in_goal_area = False
        self.celebration_text = ""
        
    def check_ball_player_collision(self):
        # Get player rectangle
        player_rect = self.player.get_rect()
        
        # Check if ball overlaps with player rectangle
        ball_rect = self.ball.get_rect()
        
        if player_rect.colliderect(ball_rect):
            # Calculate distance for more precise collision
            player_center_x = self.player.x + self.player.width // 2
            player_center_y = self.player.y + self.player.height // 2
            
            dx = self.ball.x - player_center_x
            dy = self.ball.y - player_center_y
            distance = math.sqrt(dx**2 + dy**2)
            
            if distance < self.ball.radius + 20:  # Collision threshold
                return True
        return False
        
    def handle_ball_player_collision(self):
        if self.check_ball_player_collision():
            # Calculate kick direction and power
            player_center_x = self.player.x + self.player.width // 2
            player_center_y = self.player.y + self.player.height // 2
            
            dx = self.ball.x - player_center_x
            dy = self.ball.y - player_center_y
            distance = math.sqrt(dx**2 + dy**2)
            
            if distance > 0:  # Avoid division by zero
                kick_power = self.power / 100 * 20 + 6  # Stronger kicks to challenge goalkeeper
                
                # Normalize direction
                dx /= distance
                dy /= distance
                
                # Apply kick with some randomness for realism
                self.ball.vx = dx * kick_power + random.uniform(-1, 1)
                self.ball.vy = dy * kick_power + random.uniform(-1, 1)
                
                # Push ball away from player to prevent sticking
                self.ball.x = player_center_x + dx * (self.ball.radius + 25)
                self.ball.y = player_center_y + dy * (self.ball.radius + 25)
    
    def create_goal_celebration(self):
        # Create celebration particles
        goal_center_x = self.goal.x + self.goal.width // 2
        goal_center_y = self.goal.y + self.goal.height // 2
        
        for _ in range(80):  # More particles for bigger celebration
            particle = Particle(goal_center_x + random.randint(-100, 100), 
                               goal_center_y + random.randint(-80, 80))
            self.particles.append(particle)
    
    def create_save_effect(self):
        # Create smaller particle effect for saves
        keeper_x = self.goalkeeper.x + self.goalkeeper.width // 2
        keeper_y = self.goalkeeper.y + self.goalkeeper.height // 2
        
        for _ in range(20):
            particle = Particle(keeper_x + random.randint(-30, 30), 
                               keeper_y + random.randint(-30, 30))
            particle.color = random.choice([YELLOW, ORANGE, WHITE])
            self.particles.append(particle)
    
    def update_particles(self):
        # Update and remove dead particles
        self.particles = [p for p in self.particles if p.life > 0]
        for particle in self.particles:
            particle.update()
    
    def draw_particles(self):
        for particle in self.particles:
            particle.draw(self.screen)
    
    def reset_ball(self):
        self.ball.x = 200
        self.ball.y = HEIGHT // 2 + random.randint(-100, 100)
        self.ball.vx = 0
        self.ball.vy = 0
        
    def draw_field(self):
        # Draw grass field with texture
        self.screen.fill(GREEN)
        
        # Add grass texture with small lines
        for i in range(0, WIDTH, 20):
            for j in range(0, HEIGHT, 20):
                if random.random() < 0.1:
                    darker_green = (max(0, GREEN[0] - 20), max(0, GREEN[1] - 20), max(0, GREEN[2] - 20))
                    pygame.draw.circle(self.screen, darker_green, (i, j), 2)
        
        # Draw field lines
        # Center circle
        pygame.draw.circle(self.screen, WHITE, (WIDTH // 2, HEIGHT // 2), 80, 4)
        pygame.draw.circle(self.screen, WHITE, (WIDTH // 2, HEIGHT // 2), 8)
        
        # Center line
        pygame.draw.line(self.screen, WHITE, (WIDTH // 2, 0), (WIDTH // 2, HEIGHT), 4)
        
        # Penalty area (18-yard box)
        penalty_width = 220
        penalty_height = 240
        penalty_x = WIDTH - penalty_width
        penalty_y = HEIGHT // 2 - penalty_height // 2
        pygame.draw.rect(self.screen, WHITE, (penalty_x, penalty_y, penalty_width, penalty_height), 4)
        
        # Goal area (6-yard box)
        goal_area_width = 100
        goal_area_height = 140
        goal_area_x = WIDTH - goal_area_width
        goal_area_y = HEIGHT // 2 - goal_area_height // 2
        pygame.draw.rect(self.screen, WHITE, (goal_area_x, goal_area_y, goal_area_width, goal_area_height), 4)
        
        # Penalty spot
        penalty_spot_x = WIDTH - 130
        penalty_spot_y = HEIGHT // 2
        pygame.draw.circle(self.screen, WHITE, (penalty_spot_x, penalty_spot_y), 6)
        
        # Corner arcs
        pygame.draw.arc(self.screen, WHITE, (-30, -30, 60, 60), 0, math.pi/2, 4)
        pygame.draw.arc(self.screen, WHITE, (-30, HEIGHT-30, 60, 60), -math.pi/2, 0, 4)
    
    def draw_power_meter(self):
        if self.charging:
            # Power meter background
            meter_x, meter_y = 50, 50
            meter_width, meter_height = 250, 25
            
            # Outer border
            pygame.draw.rect(self.screen, BLACK, (meter_x - 3, meter_y - 3, meter_width + 6, meter_height + 6))
            pygame.draw.rect(self.screen, WHITE, (meter_x, meter_y, meter_width, meter_height))
            
            # Power bar with gradient effect
            power_width = int((self.power / 100) * meter_width)
            if self.power < 30:
                color = GREEN
            elif self.power < 60:
                color = YELLOW
            elif self.power < 80:
                color = ORANGE
            else:
                color = RED
                
            pygame.draw.rect(self.screen, color, (meter_x, meter_y, power_width, meter_height))
            
            # Power bar segments
            for i in range(1, 10):
                segment_x = meter_x + (meter_width // 10) * i
                pygame.draw.line(self.screen, BLACK, (segment_x, meter_y), (segment_x, meter_y + meter_height), 1)
            
            # Power text
            power_text = self.medium_font.render(f"POWER: {int(self.power)}%", True, BLACK)
            self.screen.blit(power_text, (meter_x, meter_y + 30))
    
    def draw_ui(self):
        # Score and saves display
        ui_bg = pygame.Rect(10, 10, 200, 80)
        pygame.draw.rect(self.screen, BLACK, ui_bg)
        pygame.draw.rect(self.screen, WHITE, ui_bg, 3)
        
        score_text = self.font.render(f"GOALS: {self.score}", True, WHITE)
        saves_text = self.font.render(f"SAVES: {self.saves}", True, YELLOW)
        self.screen.blit(score_text, (20, 25))
        self.screen.blit(saves_text, (20, 55))
        
        # Instructions
        if self.score == 0 and self.saves == 0:
            inst_bg = pygame.Rect(10, HEIGHT - 140, 550, 130)
            pygame.draw.rect(self.screen, BLACK, inst_bg)
            pygame.draw.rect(self.screen, WHITE, inst_bg, 2)
            
            font_small = pygame.font.Font(None, 24)
            inst1 = font_small.render("WASD or Arrow Keys - Move Player", True, WHITE)
            inst2 = font_small.render("SPACE - Hold to charge power, release to kick", True, WHITE)
            inst3 = font_small.render("R - Reset ball position", True, WHITE)
            inst4 = font_small.render("Beat the goalkeeper and score goals!", True, YELLOW)
            inst5 = font_small.render("Images: player.png, ball.png, goalkeeper.png", True, GRAY)
            
            self.screen.blit(inst1, (20, HEIGHT - 130))
            self.screen.blit(inst2, (20, HEIGHT - 105))
            self.screen.blit(inst3, (20, HEIGHT - 80))
            self.screen.blit(inst4, (20, HEIGHT - 55))
            self.screen.blit(inst5, (20, HEIGHT - 30))
        
        # Goal celebration message
        if self.show_goal_message:
            # Animated text size and color
            time_factor = (pygame.time.get_ticks() - self.goal_timer) / 1000
            scale = 1 + math.sin(time_factor * 12) * 0.15
            
            # Rainbow effect
            color_shift = int((time_factor * 5) % 6)
            colors = [RED, ORANGE, YELLOW, GREEN, BLUE, PURPLE]
            text_color = colors[color_shift]
            
            # Create large GOAL text
            goal_font = pygame.font.Font(None, int(140 * scale))
            goal_text = goal_font.render("GOAL!", True, text_color)
            
            # Add multiple text shadows for glow effect
            shadow_offsets = [(4, 4), (3, 3), (2, 2), (1, 1)]
            for offset in shadow_offsets:
                shadow_text = goal_font.render("GOAL!", True, BLACK)
                shadow_rect = shadow_text.get_rect(center=(WIDTH // 2 + offset[0], HEIGHT // 2 - 100 + offset[1]))
                self.screen.blit(shadow_text, shadow_rect)
            
            text_rect = goal_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 100))
            self.screen.blit(goal_text, text_rect)
            
            # Celebration text
            if hasattr(self, 'celebration_text'):
                celeb_font = pygame.font.Font(None, int(60 * (1 + math.sin(time_factor * 8) * 0.1)))
                celeb_text = celeb_font.render(self.celebration_text, True, GOLD)
                celeb_rect = celeb_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 30))
                self.screen.blit(celeb_text, celeb_rect)
        
        # Save message
        if self.show_save_message:
            time_factor = (pygame.time.get_ticks() - self.save_timer) / 1000
            save_font = pygame.font.Font(None, 72)
            save_text = save_font.render("GREAT SAVE!", True, ORANGE)
            save_rect = save_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 50))
            
            # Add shadow
            shadow_text = save_font.render("GREAT SAVE!", True, BLACK)
            shadow_rect = shadow_text.get_rect(center=(WIDTH // 2 + 2, HEIGHT // 2 + 52))
            self.screen.blit(shadow_text, shadow_rect)
            self.screen.blit(save_text, save_rect)
    
    def run(self):
        running = True
        
        while running:
            dt = self.clock.tick(FPS)
            
            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        if self.check_ball_player_collision():
                            self.charging = True
                            self.power = 0
                    elif event.key == pygame.K_r:
                        # Reset ball position
                        self.reset_ball()
                elif event.type == pygame.KEYUP:
                    if event.key == pygame.K_SPACE and self.charging:
                        self.charging = False
                        self.handle_ball_player_collision()
                        self.power = 0
            
            # Get pressed keys
            keys = pygame.key.get_pressed()
            
            # Update power when charging
            if self.charging:
                self.power = min(100, self.power + 2.5)
            
            # Store previous ball position to detect saves
            prev_ball_in_goal_area = (self.ball.x > self.goal.x - 50 and 
                                    self.goal.y <= self.ball.y <= self.goal.y + self.goal.height)
            
            # Update game objects
            self.player.update(keys)
            self.ball.update(self.goal, self.goalkeeper)
            self.goalkeeper.update(self.ball)
            
            # Check for goal
            if self.goal.check_goal(self.ball):
                if not self.show_goal_message:
                    self.score += 1
                    self.show_goal_message = True
                    self.goal_timer = pygame.time.get_ticks()
                    self.create_goal_celebration()
                    
                    # Different celebration messages
                    celebrations = [
                        "Amazing Shot!", "What a Goal!", "Incredible!", 
                        "Fantastic!", "Outstanding!", "Perfect Aim!"
                    ]
                    self.celebration_text = random.choice(celebrations)
            
            # Check for goalkeeper save
            current_ball_in_goal_area = (self.ball.x > self.goal.x - 50 and 
                                       self.goal.y <= self.ball.y <= self.goal.y + self.goal.height)
            
            # Detect if ball was heading toward goal but goalkeeper deflected it
            if (prev_ball_in_goal_area and not current_ball_in_goal_area and 
                self.ball.vx < 0 and not self.show_save_message and not self.show_goal_message):
                self.saves += 1
                self.show_save_message = True
                self.save_timer = pygame.time.get_ticks()
                self.create_save_effect()
            
            # Update particle effects
            self.update_particles()
            
            # Hide messages after time
            if self.show_goal_message and pygame.time.get_ticks() - self.goal_timer > 3000:
                self.show_goal_message = False
                self.reset_ball()
                
            if self.show_save_message and pygame.time.get_ticks() - self.save_timer > 2000:
                self.show_save_message = False
            
            # Drawing
            self.draw_field()
            self.goal.draw(self.screen)
            self.goalkeeper.draw(self.screen)
            self.player.draw(self.screen)
            self.ball.draw(self.screen)
            self.draw_particles()
            self.draw_power_meter()
            self.draw_ui()
            
            pygame.display.flip()
        
        pygame.quit()

# Run the game
if __name__ == "__main__":
    game = Game()
    game.run()