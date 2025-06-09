import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.patches import Circle
import random
import time

class PathCollectorSim:
    def __init__(self):
        # Path parameters
        self.path_radius = 5.0
        self.path_points = 200
        self.deviation_strength = 1.4  # More variation
        
        # Player parameters
        self.player_pos = 0  # Position along path (0-1)
        self.player_speed = 0.01  # Speed along path per frame
        self.picking_time = 2.0  # Time to pick a flower (seconds)
        self.is_picking = False
        self.picking_start_time = 0
        self.picking_flower_idx = None
        
        # Flower parameters
        self.max_flowers = 15
        self.flower_respawn_rate = 0.02  # Probability per frame
        self.flower_pickup_distance = 0.5  # Increased pickup distance
        self.flower_detection_distance = 0.8  # Larger detection radius for slowing down
        
        # Animation parameters
        self.fps = 30
        self.paused = False
        self.speed_multiplier = 1.0
        
        # Initialize components
        self.generate_path()
        self.initialize_flowers()
        self.setup_plot()
        
    def generate_path(self):
        """Generate a roughly circular path with deviation"""
        angles = np.linspace(0, 2*np.pi, self.path_points, endpoint=False)
        
        # Base circular path
        base_x = self.path_radius * np.cos(angles)
        base_y = self.path_radius * np.sin(angles)
        
        # Generate random phase shifts for unique paths each time
        phase_x1 = random.uniform(0, 2*np.pi)
        phase_x2 = random.uniform(0, 2*np.pi)
        phase_x3 = random.uniform(0, 2*np.pi)
        phase_y1 = random.uniform(0, 2*np.pi)
        phase_y2 = random.uniform(0, 2*np.pi)
        phase_y3 = random.uniform(0, 2*np.pi)
        
        # Generate random amplitude coefficients (more variation, still no loops)
        amp_x1 = random.uniform(0.5, 0.8)  # Primary deviation - more pronounced
        amp_x2 = random.uniform(0.2, 0.4)  # Secondary - increased
        amp_x3 = random.uniform(0.1, 0.2)  # Tertiary - more noticeable detail
        amp_y1 = random.uniform(0.5, 0.8)  # Primary deviation - more pronounced
        amp_y2 = random.uniform(0.2, 0.4)  # Secondary - increased  
        amp_y3 = random.uniform(0.1, 0.2)  # Tertiary - more noticeable detail
        
        # Add deviation using lower frequency waves for smooth, large-scale curves
        deviation_x = self.deviation_strength * (
            amp_x1 * np.sin(2 * angles + phase_x1) +   # Reduced frequency: 3->2
            amp_x2 * np.sin(4 * angles + phase_x2) +   # Reduced frequency: 7->4
            amp_x3 * np.sin(6 * angles + phase_x3)     # Reduced frequency: 11->6
        )
        deviation_y = self.deviation_strength * (
            amp_y1 * np.cos(2 * angles + phase_y1) +   # Reduced frequency: 5->2
            amp_y2 * np.cos(3 * angles + phase_y2) +   # Reduced frequency: 9->3
            amp_y3 * np.cos(5 * angles + phase_y3)     # Reduced frequency: 13->5
        )
        
        self.path_x = base_x + deviation_x
        self.path_y = base_y + deviation_y
        
    def initialize_flowers(self):
        """Initialize flowers along the path"""
        self.flowers = []
        for _ in range(random.randint(5, self.max_flowers)):
            self.spawn_flower()
            
    def spawn_flower(self):
        """Spawn a new flower at a random position along the path"""
        if len(self.flowers) < self.max_flowers:
            path_pos = random.random()
            idx = int(path_pos * len(self.path_x))
            
            # Add small random offset from path
            offset_dist = random.uniform(0.1, 0.4)
            offset_angle = random.uniform(0, 2*np.pi)
            
            flower_x = self.path_x[idx] + offset_dist * np.cos(offset_angle)
            flower_y = self.path_y[idx] + offset_dist * np.sin(offset_angle)
            
            self.flowers.append({
                'x': flower_x,
                'y': flower_y,
                'path_pos': path_pos,
                'picked': False
            })
    
    def setup_plot(self):
        """Setup the matplotlib figure and axes"""
        # Get screen dimensions and create fullscreen figure
        import tkinter as tk
        try:
            root = tk.Tk()
            screen_width = root.winfo_screenwidth()
            screen_height = root.winfo_screenheight()
            root.destroy()
            
            # Calculate figure size in inches (assuming 100 DPI)
            fig_width = screen_width / 100
            fig_height = screen_height / 100
        except:
            # Fallback if tkinter fails
            fig_width, fig_height = 14, 10
        
        self.fig = plt.figure(figsize=(fig_width, fig_height))
        
        # Make fullscreen and remove all margins
        self.ax = self.fig.add_subplot(111)
        self.fig.subplots_adjust(left=0.01, right=0.99, top=0.95, bottom=0.05)
        
        # Calculate dynamic plot limits based on aspect ratio
        aspect_ratio = fig_width / fig_height
        if aspect_ratio > 1:  # Wider screen
            self.plot_limit = 8 * aspect_ratio * 0.6  # Scale based on width
        else:  # Taller screen
            self.plot_limit = 8 / aspect_ratio * 0.6  # Scale based on height
            
        # Set up the main plot area with dynamic limits
        self.ax.set_xlim(-self.plot_limit, self.plot_limit)
        self.ax.set_ylim(-self.plot_limit, self.plot_limit)
        self.ax.set_aspect('equal')
        self.ax.grid(True, alpha=0.2)
        
        # Remove axis ticks for cleaner look
        self.ax.set_xticks([])
        self.ax.set_yticks([])
        
        # Calculate dynamic sizing based on plot area
        line_width = max(2, int(self.plot_limit * 0.3))
        player_size = max(10, int(self.plot_limit * 1.2))
        flower_size = max(12, int(self.plot_limit * 1.5))
        
        # Plot path
        self.ax.plot(self.path_x, self.path_y, 'k-', linewidth=line_width, alpha=0.8, label='Path')
        
        # Initialize plot elements with dynamic sizes
        self.player_dot, = self.ax.plot([], [], 'bo', markersize=player_size, label='Player', zorder=5)
        self.flower_dots, = self.ax.plot([], [], 'r*', markersize=flower_size, label='Flowers', zorder=4)
        self.picking_circle = Circle((0, 0), self.flower_pickup_distance, 
                                   fill=False, color='green', linewidth=line_width, alpha=0, zorder=3)
        self.detection_circle = Circle((0, 0), self.flower_detection_distance,
                                     fill=False, color='orange', linewidth=max(1, line_width-1), alpha=0, zorder=2)
        self.ax.add_patch(self.picking_circle)
        self.ax.add_patch(self.detection_circle)
        
        # Dynamic font sizes
        title_size = max(16, int(self.plot_limit * 2))
        status_size = max(10, int(self.plot_limit * 1.2))
        control_size = max(8, int(self.plot_limit * 0.8))
        
        # Create title at the top of the figure
        self.fig.suptitle('Path Collector Simulation', fontsize=title_size, fontweight='bold', y=0.97)
        
        # Position status text in top-left corner with dynamic positioning
        status_x = -self.plot_limit * 0.9
        status_y = self.plot_limit * 0.85
        self.status_text = self.ax.text(status_x, status_y, '', fontsize=status_size, fontweight='bold',
                                       bbox=dict(boxstyle="round,pad=0.5", facecolor="lightblue", alpha=0.9),
                                       verticalalignment='top', zorder=10)
        
        # Position controls text in top-right corner with dynamic positioning
        controls_text = ("Controls:\nSPACE - Pause/Unpause\nUP/DOWN - Speed\nR - Reset")
        control_x = self.plot_limit * 0.9
        control_y = self.plot_limit * 0.85
        self.controls_text = self.ax.text(control_x, control_y, controls_text, fontsize=control_size,
                                         bbox=dict(boxstyle="round,pad=0.4", facecolor="lightyellow", alpha=0.9),
                                         verticalalignment='top', horizontalalignment='right', zorder=10)
        
        # Custom legend in bottom-right corner with dynamic sizing
        legend_marker_size = max(6, int(self.plot_limit * 0.8))
        legend_elements = [
            plt.Line2D([0], [0], color='black', linewidth=line_width, label='Path'),
            plt.Line2D([0], [0], marker='o', color='blue', markersize=legend_marker_size, linestyle='None', label='Player'),
            plt.Line2D([0], [0], marker='*', color='red', markersize=legend_marker_size+2, linestyle='None', label='Flowers'),
            plt.Line2D([0], [0], color='green', linewidth=line_width, label='Picking Range'),
            plt.Line2D([0], [0], color='orange', linewidth=max(1, line_width-1), label='Detection Range')
        ]
        legend_size = max(8, int(self.plot_limit * 0.7))
        self.ax.legend(handles=legend_elements, loc='lower right', fontsize=legend_size, 
                      bbox_to_anchor=(0.98, 0.02), framealpha=0.9)
        
        # Connect keyboard events
        self.fig.canvas.mpl_connect('key_press_event', self.on_key_press)
        
    def maximize_window(self):
        """Maximize the matplotlib window using multiple methods"""
        try:
            mng = plt.get_current_fig_manager()
            
            # Try different backends and methods
            if hasattr(mng, 'window'):
                if hasattr(mng.window, 'state'):
                    # TkAgg backend
                    mng.window.state('zoomed')
                elif hasattr(mng.window, 'showMaximized'):
                    # Qt backend
                    mng.window.showMaximized()
                elif hasattr(mng.window, 'maximize'):
                    # Some other backends
                    mng.window.maximize()
            elif hasattr(mng, 'frame'):
                # Alternative for some backends
                mng.frame.Maximize(True)
            elif hasattr(mng, 'full_screen_toggle'):
                # Last resort
                mng.full_screen_toggle()
        except Exception as e:
            print(f"Could not maximize window: {e}")
            print("Window will open in default size - you can manually maximize it")
        
    def on_key_press(self, event):
        """Handle keyboard input"""
        if event.key == ' ':  # Space to pause/unpause
            self.paused = not self.paused
        elif event.key == 'up':  # Speed up
            self.speed_multiplier = min(self.speed_multiplier * 1.5, 5.0)
        elif event.key == 'down':  # Slow down
            self.speed_multiplier = max(self.speed_multiplier / 1.5, 0.2)
        elif event.key == 'r':  # Reset
            self.reset_simulation()
            
    def reset_simulation(self):
        """Reset the simulation"""
        self.player_pos = 0
        self.is_picking = False
        self.picking_flower_idx = None
        self.flowers.clear()
        self.initialize_flowers()
        
    def get_player_position(self):
        """Get current player x,y coordinates"""
        idx = int(self.player_pos * len(self.path_x)) % len(self.path_x)
        return self.path_x[idx], self.path_y[idx]
        
    def update_player(self):
        """Update player position and flower picking"""
        if self.paused:
            return
            
        current_time = time.time()
        
        # Handle flower picking
        if self.is_picking:
            elapsed = current_time - self.picking_start_time
            if elapsed >= self.picking_time:
                # Finish picking
                if self.picking_flower_idx is not None:
                    self.flowers[self.picking_flower_idx]['picked'] = True
                self.is_picking = False
                self.picking_flower_idx = None
                # After picking, immediately check for more flowers before moving
                self.check_for_nearby_flowers()
                return
            else:
                # Still picking, don't move
                return
        
        # Get current position to check for flowers
        player_x, player_y = self.get_player_position()
        
        # Check for flowers to pick first (before moving)
        if self.check_for_nearby_flowers():
            return  # Started picking, don't move
        
        # Calculate movement speed based on nearby flowers
        movement_speed = self.calculate_movement_speed(player_x, player_y)
        
        # Move player
        self.player_pos += movement_speed
        if self.player_pos >= 1.0:
            self.player_pos -= 1.0
    
    def check_for_nearby_flowers(self):
        """Check for flowers within pickup distance and start picking if found"""
        player_x, player_y = self.get_player_position()
        current_time = time.time()
        
        # Find closest flower within pickup distance
        closest_flower = None
        closest_distance = float('inf')
        closest_idx = None
        
        for i, flower in enumerate(self.flowers):
            if not flower['picked']:
                dist = np.sqrt((player_x - flower['x'])**2 + (player_y - flower['y'])**2)
                if dist <= self.flower_pickup_distance and dist < closest_distance:
                    closest_distance = dist
                    closest_flower = flower
                    closest_idx = i
        
        if closest_flower is not None:
            # Start picking the closest flower
            self.is_picking = True
            self.picking_start_time = current_time
            self.picking_flower_idx = closest_idx
            return True
        
        return False
    
    def calculate_movement_speed(self, player_x, player_y):
        """Calculate movement speed based on nearby flowers"""
        base_speed = self.player_speed * self.speed_multiplier
        
        # Check if there are any flowers nearby that would slow us down
        min_distance = float('inf')
        for flower in self.flowers:
            if not flower['picked']:
                dist = np.sqrt((player_x - flower['x'])**2 + (player_y - flower['y'])**2)
                min_distance = min(min_distance, dist)
        
        # Slow down when approaching flowers
        if min_distance < self.flower_detection_distance:
            # Slow down more as we get closer to flowers
            slowdown_factor = max(0.2, min_distance / self.flower_detection_distance)
            return base_speed * slowdown_factor
        
        return base_speed
    
    def update_flowers(self):
        """Update flower state and respawn new ones"""
        if self.paused:
            return
            
        # Remove picked flowers
        self.flowers = [f for f in self.flowers if not f['picked']]
        
        # Randomly spawn new flowers
        if random.random() < self.flower_respawn_rate and len(self.flowers) < self.max_flowers:
            self.spawn_flower()
    
    def animate(self, frame):
        """Animation function called by matplotlib"""
        self.update_player()
        self.update_flowers()
        
        # Update player position
        player_x, player_y = self.get_player_position()
        self.player_dot.set_data([player_x], [player_y])
        
        # Update flowers
        if self.flowers:
            flower_x = [f['x'] for f in self.flowers if not f['picked']]
            flower_y = [f['y'] for f in self.flowers if not f['picked']]
            self.flower_dots.set_data(flower_x, flower_y)
        else:
            self.flower_dots.set_data([], [])
        
        # Update picking circle
        if self.is_picking:
            self.picking_circle.center = (player_x, player_y)
            self.picking_circle.set_alpha(0.5)
            elapsed = time.time() - self.picking_start_time
            progress = min(elapsed / self.picking_time, 1.0)
            self.picking_circle.set_linewidth(2 + 3 * progress)
        else:
            self.picking_circle.set_alpha(0)
        
        # Update detection circle (show when slowing down for flowers)
        min_flower_dist = float('inf')
        for flower in self.flowers:
            if not flower['picked']:
                dist = np.sqrt((player_x - flower['x'])**2 + (player_y - flower['y'])**2)
                min_flower_dist = min(min_flower_dist, dist)
        
        if min_flower_dist < self.flower_detection_distance and not self.is_picking:
            self.detection_circle.center = (player_x, player_y)
            self.detection_circle.set_alpha(0.2)
        else:
            self.detection_circle.set_alpha(0)
        
        # Update status text
        active_flowers = len([f for f in self.flowers if not f['picked']])
        status = f"Flowers: {active_flowers}\nSpeed: {self.speed_multiplier:.1f}x"
        if self.is_picking:
            elapsed = time.time() - self.picking_start_time
            progress = min(elapsed / self.picking_time, 1.0) * 100
            status += f"\nPicking: {progress:.0f}%"
        if self.paused:
            status += "\nPAUSED"
        self.status_text.set_text(status)
        
        return self.player_dot, self.flower_dots, self.picking_circle, self.detection_circle, self.status_text, self.controls_text
    
    def run(self):
        """Start the simulation"""
        print("Starting Path Collector Simulation...")
        print("Controls:")
        print("  SPACE - Pause/Unpause")
        print("  UP Arrow - Speed up")
        print("  DOWN Arrow - Slow down") 
        print("  R - Reset simulation")
        print("  Close window to exit")
        
        # Create animation
        ani = animation.FuncAnimation(
            self.fig, self.animate, interval=1000//self.fps, blit=True
        )
        
        plt.tight_layout()
        
        # Try to maximize window after showing
        plt.show(block=False)  # Non-blocking show
        self.maximize_window()  # Try to maximize
        
        plt.show()  # Now show normally
        
        return ani

if __name__ == "__main__":
    sim = PathCollectorSim()
    ani = sim.run() 