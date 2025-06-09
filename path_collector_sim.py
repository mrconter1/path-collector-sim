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
        
        # Multi-player parameters
        self.num_players = 6  # 5 forward + 1 reverse
        self.players = []
        self.base_player_speed = 0.01  # Base speed along path per frame
        self.picking_time = 2.0  # Time to pick a flower (seconds)
        
                # Initialize all players
        for i in range(self.num_players):
            # Generate random but consistent speed for each player (85%-115% of base)
            speed_multiplier = random.uniform(0.85, 1.15)
            
            # Last player goes in reverse direction
            is_reverse = (i == self.num_players - 1)
            
            player = {
                'id': i,
                'pos': i / self.num_players,  # Spread players around the path
                'speed': self.base_player_speed * speed_multiplier,  # Random varied speeds
                'reverse': is_reverse,  # Direction flag
                'is_picking': False,
                'picking_start_time': 0,
                'picking_flower_idx': None,
                'flower_count': 0,
                'color': ['blue', 'red', 'green', 'orange', 'purple', 'cyan'][i]
            }
            self.players.append(player)
        
        # Flower parameters
        self.max_flowers = 15
        self.flower_respawn_rate = 0.04  # Increased spawn frequency
        self.flower_pickup_distance = 0.5  # Increased pickup distance
        self.flower_detection_distance = 0.8  # Larger detection radius for slowing down
        
        # Animation parameters
        self.fps = 30
        self.paused = False
        self.speed_multiplier = 1.0
        
        # Graph tracking parameters
        self.start_time = None
        self.player_data_points = [[] for _ in range(self.num_players)]  # Each contains (time, count) tuples
        self.last_flower_counts = [0 for _ in range(self.num_players)]  # Track last count to detect changes
        
        # Initialize components
        self.generate_path()
        self.initialize_flowers()
        self.setup_plot()
        
    def generate_path(self):
        """Generate a roughly circular path with deviation"""
        # Use endpoint=True and add one extra point to ensure smooth closure
        angles = np.linspace(0, 2*np.pi, self.path_points + 1, endpoint=True)
        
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
        
        path_x = base_x + deviation_x
        path_y = base_y + deviation_y
        
        # Ensure perfect closure by making the last point exactly equal to the first
        path_x[-1] = path_x[0]
        path_y[-1] = path_y[0]
        
        self.path_x = path_x
        self.path_y = path_y
        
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
        
        # Create side-by-side subplots
        self.ax_track = self.fig.add_subplot(121)  # Left side - track
        self.ax_graph = self.fig.add_subplot(122)  # Right side - graph
        self.fig.subplots_adjust(left=0.02, right=0.98, top=0.93, bottom=0.07, wspace=0.15)
        
        # Calculate dynamic plot limits based on aspect ratio (for track subplot)
        track_aspect_ratio = (fig_width / 2) / fig_height  # Half width for track
        if track_aspect_ratio > 1:  # Wider screen
            self.plot_limit = 8 * track_aspect_ratio * 0.8  # Scale based on width
        else:  # Taller screen
            self.plot_limit = 8 / track_aspect_ratio * 0.8  # Scale based on height
            
        # Set up the track plot area with dynamic limits
        self.ax_track.set_xlim(-self.plot_limit, self.plot_limit)
        self.ax_track.set_ylim(-self.plot_limit, self.plot_limit)
        self.ax_track.set_aspect('equal')
        self.ax_track.grid(True, alpha=0.2)
        self.ax_track.set_title('Path Collector Track', fontsize=16, fontweight='bold')
        
        # Remove axis ticks for cleaner look
        self.ax_track.set_xticks([])
        self.ax_track.set_yticks([])
        
        # Set up the graph plot area
        self.ax_graph.set_xlim(0, 60)  # Start with 60 seconds
        self.ax_graph.set_ylim(0, 20)  # Start with up to 20 flowers
        self.ax_graph.grid(True, alpha=0.3)
        self.ax_graph.set_xlabel('Time (seconds)', fontsize=12)
        self.ax_graph.set_ylabel('Cumulative Flowers Collected', fontsize=12)
        self.ax_graph.set_title('Collection Progress Over Time', fontsize=16, fontweight='bold')
        
        # Calculate dynamic sizing based on plot area
        line_width = max(2, int(self.plot_limit * 0.3))
        player_size = max(10, int(self.plot_limit * 1.2))
        flower_size = max(12, int(self.plot_limit * 1.5))
        
        # Dynamic font sizes (calculate early so they can be used)
        title_size = max(16, int(self.plot_limit * 2))
        status_size = max(10, int(self.plot_limit * 1.2))
        control_size = max(8, int(self.plot_limit * 0.8))
        
        # Plot path on track subplot
        self.ax_track.plot(self.path_x, self.path_y, 'k-', linewidth=line_width, alpha=0.8, label='Path')
        
        # Initialize plot elements for multiple players on track
        self.player_dots = []
        self.player_labels = []
        for i, player in enumerate(self.players):
            dot, = self.ax_track.plot([], [], 'o', color=player['color'], markersize=player_size, 
                                    label=f'Player {i+1}', zorder=5)
            self.player_dots.append(dot)
            
            # Add text label for each player showing their score
            label = self.ax_track.text(0, 0, f'P{i+1}: 0', fontsize=status_size-2, fontweight='bold',
                                     color=player['color'], ha='center', va='center', zorder=6,
                                     bbox=dict(boxstyle="round,pad=0.2", facecolor="white", alpha=0.8))
            self.player_labels.append(label)
            
        self.flower_dots, = self.ax_track.plot([], [], 'r*', markersize=flower_size, label='Flowers', zorder=4)
        self.picking_circle = Circle((0, 0), self.flower_pickup_distance, 
                                   fill=False, color='green', linewidth=line_width, alpha=0, zorder=3)
        self.detection_circle = Circle((0, 0), self.flower_detection_distance,
                                     fill=False, color='orange', linewidth=max(1, line_width-1), alpha=0, zorder=2)
        self.ax_track.add_patch(self.picking_circle)
        self.ax_track.add_patch(self.detection_circle)
        
        # Initialize graph lines for each player
        self.graph_lines = []
        for i, player in enumerate(self.players):
            line, = self.ax_graph.plot([], [], color=player['color'], linewidth=3, 
                                     linestyle='-', alpha=0.8, label=f'Player {i+1}')
            self.graph_lines.append(line)
        
        # Create title at the top of the figure
        self.fig.suptitle('Path Collector Simulation - Multi-Player Racing', fontsize=title_size, fontweight='bold', y=0.97)
        
        # Position status text in top-left corner of track with dynamic positioning
        status_x = -self.plot_limit * 0.9
        status_y = self.plot_limit * 0.85
        self.status_text = self.ax_track.text(status_x, status_y, '', fontsize=status_size, fontweight='bold',
                                            bbox=dict(boxstyle="round,pad=0.5", facecolor="lightblue", alpha=0.9),
                                            verticalalignment='top', zorder=10)
        
        # Position controls text in top-right corner of track with dynamic positioning
        controls_text = ("Controls:\nSPACE - Pause/Unpause\nUP/DOWN - Speed\nR - Reset")
        control_x = self.plot_limit * 0.9
        control_y = self.plot_limit * 0.85
        self.controls_text = self.ax_track.text(control_x, control_y, controls_text, fontsize=control_size,
                                               bbox=dict(boxstyle="round,pad=0.4", facecolor="lightyellow", alpha=0.9),
                                               verticalalignment='top', horizontalalignment='right', zorder=10)
        
        # Add legends to both subplots
        legend_marker_size = max(6, int(self.plot_limit * 0.8))
        
        # Track legend
        track_legend_elements = [
            plt.Line2D([0], [0], color='black', linewidth=line_width, label='Path'),
            plt.Line2D([0], [0], marker='*', color='red', markersize=legend_marker_size+2, linestyle='None', label='Flowers'),
            plt.Line2D([0], [0], color='green', linewidth=line_width, label='Picking Range'),
            plt.Line2D([0], [0], color='orange', linewidth=max(1, line_width-1), label='Detection Range')
        ]
        legend_size = max(8, int(self.plot_limit * 0.7))
        self.ax_track.legend(handles=track_legend_elements, loc='lower right', fontsize=legend_size, 
                           bbox_to_anchor=(0.98, 0.02), framealpha=0.9)
        
        # Graph legend
        self.ax_graph.legend(loc='upper left', fontsize=10, framealpha=0.9)
        
        # Connect keyboard events
        self.fig.canvas.mpl_connect('key_press_event', self.on_key_press)
        
    def setup_track_plot(self):
        """Setup the track subplot elements"""
        # Calculate dynamic sizing
        line_width = max(2, int(self.plot_limit * 0.3))
        player_size = max(10, int(self.plot_limit * 1.2))
        flower_size = max(12, int(self.plot_limit * 1.5))
        status_size = max(10, int(self.plot_limit * 1.2))
        control_size = max(8, int(self.plot_limit * 0.8))
        
        # Set up the track plot area
        self.ax_track.set_xlim(-self.plot_limit, self.plot_limit)
        self.ax_track.set_ylim(-self.plot_limit, self.plot_limit)
        self.ax_track.set_aspect('equal')
        self.ax_track.grid(True, alpha=0.2)
        self.ax_track.set_title('Path Collector Track', fontsize=16, fontweight='bold')
        self.ax_track.set_xticks([])
        self.ax_track.set_yticks([])
        
        # Plot path
        self.ax_track.plot(self.path_x, self.path_y, 'k-', linewidth=line_width, alpha=0.8, label='Path')
        
        # Reinitialize plot elements
        self.player_dots = []
        self.player_labels = []
        for i, player in enumerate(self.players):
            dot, = self.ax_track.plot([], [], 'o', color=player['color'], markersize=player_size, 
                                    label=f'Player {i+1}', zorder=5)
            self.player_dots.append(dot)
            
            label = self.ax_track.text(0, 0, f'P{i+1}: 0', fontsize=status_size-2, fontweight='bold',
                                     color=player['color'], ha='center', va='center', zorder=6,
                                     bbox=dict(boxstyle="round,pad=0.2", facecolor="white", alpha=0.8))
            self.player_labels.append(label)
            
        self.flower_dots, = self.ax_track.plot([], [], 'r*', markersize=flower_size, label='Flowers', zorder=4)
        
        # Add circles
        self.picking_circle = Circle((0, 0), self.flower_pickup_distance, 
                                   fill=False, color='green', linewidth=line_width, alpha=0, zorder=3)
        self.detection_circle = Circle((0, 0), self.flower_detection_distance,
                                     fill=False, color='orange', linewidth=max(1, line_width-1), alpha=0, zorder=2)
        self.ax_track.add_patch(self.picking_circle)
        self.ax_track.add_patch(self.detection_circle)
        
        # Add text elements
        status_x = -self.plot_limit * 0.9
        status_y = self.plot_limit * 0.85
        self.status_text = self.ax_track.text(status_x, status_y, '', fontsize=status_size, fontweight='bold',
                                            bbox=dict(boxstyle="round,pad=0.5", facecolor="lightblue", alpha=0.9),
                                            verticalalignment='top', zorder=10)
        
        controls_text = ("Controls:\nSPACE - Pause/Unpause\nUP/DOWN - Speed\nR - Reset")
        control_x = self.plot_limit * 0.9
        control_y = self.plot_limit * 0.85
        self.controls_text = self.ax_track.text(control_x, control_y, controls_text, fontsize=control_size,
                                               bbox=dict(boxstyle="round,pad=0.4", facecolor="lightyellow", alpha=0.9),
                                               verticalalignment='top', horizontalalignment='right', zorder=10)
    
    def setup_graph_plot(self):
        """Setup the graph subplot elements"""
        self.ax_graph.set_xlim(0, 60)
        self.ax_graph.set_ylim(0, 20)
        self.ax_graph.grid(True, alpha=0.3)
        self.ax_graph.set_xlabel('Time (seconds)', fontsize=12)
        self.ax_graph.set_ylabel('Cumulative Flowers Collected', fontsize=12)
        self.ax_graph.set_title('Collection Progress Over Time', fontsize=16, fontweight='bold')
        
        # Reinitialize graph lines
        self.graph_lines = []
        for i, player in enumerate(self.players):
            line, = self.ax_graph.plot([], [], color=player['color'], linewidth=3, 
                                     linestyle='-', alpha=0.8, label=f'Player {i+1}')
            self.graph_lines.append(line)
        
        self.ax_graph.legend(loc='upper left', fontsize=10, framealpha=0.9)
        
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
        # Reset all players
        for i, player in enumerate(self.players):
            player['pos'] = i / self.num_players
            player['is_picking'] = False
            player['picking_flower_idx'] = None
            player['flower_count'] = 0
            # Generate new random speed for each player
            speed_multiplier = random.uniform(0.85, 1.15)
            player['speed'] = self.base_player_speed * speed_multiplier
            # Last player goes in reverse
            player['reverse'] = (i == self.num_players - 1)
        
        # Reset tracking data
        self.start_time = None
        self.player_data_points = [[] for _ in range(self.num_players)]
        self.last_flower_counts = [0 for _ in range(self.num_players)]
        
        # Clear and regenerate track
        self.flowers.clear()
        self.generate_path()  # Generate new random path
        self.initialize_flowers()
        
        # Update track plot with new path
        self.ax_track.clear()
        self.setup_track_plot()
        
        # Clear graph
        self.ax_graph.clear()
        self.setup_graph_plot()
        
    def get_player_position(self, player):
        """Get current player x,y coordinates"""
        idx = int(player['pos'] * len(self.path_x)) % len(self.path_x)
        return self.path_x[idx], self.path_y[idx]
        
    def update_players(self):
        """Update all players' positions and flower picking"""
        if self.paused:
            return
            
        current_time = time.time()
        
        for player in self.players:
            # Handle flower picking
            if player['is_picking']:
                elapsed = current_time - player['picking_start_time']
                if elapsed >= self.picking_time:
                    # Finish picking
                    if (player['picking_flower_idx'] is not None and 
                        player['picking_flower_idx'] < len(self.flowers)):
                        self.flowers[player['picking_flower_idx']]['picked'] = True
                        player['flower_count'] += 1
                    player['is_picking'] = False
                    player['picking_flower_idx'] = None
                    # After picking, immediately check for more flowers before moving
                    self.check_for_nearby_flowers(player)
                    continue
                else:
                    # Still picking, don't move
                    continue
            
            # Get current position to check for flowers
            player_x, player_y = self.get_player_position(player)
            
            # Check for flowers to pick first (before moving)
            if self.check_for_nearby_flowers(player):
                continue  # Started picking, don't move
            
            # Calculate movement speed based on nearby flowers
            movement_speed = self.calculate_movement_speed(player, player_x, player_y)
            
            # Move player (reverse direction for reverse player)
            if player['reverse']:
                player['pos'] -= movement_speed
                if player['pos'] < 0.0:
                    player['pos'] += 1.0
            else:
                player['pos'] += movement_speed
                if player['pos'] >= 1.0:
                    player['pos'] -= 1.0
    
    def check_for_nearby_flowers(self, player):
        """Check for flowers within pickup distance and start picking if found"""
        player_x, player_y = self.get_player_position(player)
        current_time = time.time()
        
        # Find closest flower within pickup distance that's not being picked by another player
        closest_flower = None
        closest_distance = float('inf')
        closest_idx = None
        
        for i, flower in enumerate(self.flowers):
            if not flower['picked'] and not self.is_flower_being_picked(i):
                dist = np.sqrt((player_x - flower['x'])**2 + (player_y - flower['y'])**2)
                if dist <= self.flower_pickup_distance and dist < closest_distance:
                    closest_distance = dist
                    closest_flower = flower
                    closest_idx = i
        
        if closest_flower is not None:
            # Start picking the closest available flower
            player['is_picking'] = True
            player['picking_start_time'] = current_time
            player['picking_flower_idx'] = closest_idx
            return True
        
        return False
    
    def is_flower_being_picked(self, flower_idx):
        """Check if any player is currently picking this flower"""
        for player in self.players:
            if player['is_picking'] and player['picking_flower_idx'] == flower_idx:
                return True
        return False
    
    def calculate_movement_speed(self, player, player_x, player_y):
        """Calculate movement speed based on nearby AVAILABLE flowers"""
        base_speed = player['speed'] * self.speed_multiplier
        
        # Check if there are any AVAILABLE flowers nearby that would slow us down
        min_distance = float('inf')
        for i, flower in enumerate(self.flowers):
            if not flower['picked'] and not self.is_flower_being_picked(i):
                dist = np.sqrt((player_x - flower['x'])**2 + (player_y - flower['y'])**2)
                min_distance = min(min_distance, dist)
        
        # Only slow down when approaching available flowers
        if min_distance < self.flower_detection_distance:
            # Slow down more as we get closer to available flowers
            slowdown_factor = max(0.2, min_distance / self.flower_detection_distance)
            return base_speed * slowdown_factor
        
        return base_speed
    
    def update_flowers(self):
        """Update flower state and respawn new ones"""
        if self.paused:
            return
            
        # Mark flowers for removal but don't remove them yet to maintain indices
        flowers_to_remove = []
        for i, flower in enumerate(self.flowers):
            if flower['picked']:
                # Check if any player is still referencing this flower
                still_referenced = any(
                    player['is_picking'] and player['picking_flower_idx'] == i 
                    for player in self.players
                )
                if not still_referenced:
                    flowers_to_remove.append(i)
        
        # Remove flowers in reverse order to maintain indices
        for i in reversed(flowers_to_remove):
            del self.flowers[i]
            # Update all player indices that are greater than the removed index
            for player in self.players:
                if (player['picking_flower_idx'] is not None and 
                    player['picking_flower_idx'] > i):
                    player['picking_flower_idx'] -= 1
        
        # Randomly spawn new flowers
        if random.random() < self.flower_respawn_rate and len(self.flowers) < self.max_flowers:
            self.spawn_flower()
    
    def animate(self, frame):
        """Animation function called by matplotlib"""
        if not self.paused:
            self.update_players()
            self.update_flowers()
            self.update_graph_data()
        
        # Update all player positions and labels on track
        for i, player in enumerate(self.players):
            player_x, player_y = self.get_player_position(player)
            self.player_dots[i].set_data([player_x], [player_y])
            
            # Update player label position and text
            # Position label slightly above and to the right of player
            label_offset = self.plot_limit * 0.08
            self.player_labels[i].set_position((player_x + label_offset, player_y + label_offset))
            
            # Update label text with current score, speed, and direction
            speed_percent = int((player['speed'] / self.base_player_speed) * 100)
            direction_symbol = "←" if player['reverse'] else "→"
            label_text = f'P{i+1}: {player["flower_count"]}\n{direction_symbol} {speed_percent}%'
            if player['is_picking']:
                elapsed = time.time() - player['picking_start_time']
                progress = min(elapsed / self.picking_time, 1.0) * 100
                label_text += f'\nPicking: {progress:.0f}%'
            self.player_labels[i].set_text(label_text)
        
        # Update flowers
        if self.flowers:
            flower_x = [f['x'] for f in self.flowers if not f['picked']]
            flower_y = [f['y'] for f in self.flowers if not f['picked']]
            self.flower_dots.set_data(flower_x, flower_y)
        else:
            self.flower_dots.set_data([], [])
        
        # Update picking circles (show for any player currently picking)
        picking_player = None
        for player in self.players:
            if player['is_picking']:
                picking_player = player
                break
        
        if picking_player:
            player_x, player_y = self.get_player_position(picking_player)
            self.picking_circle.center = (player_x, player_y)
            self.picking_circle.set_alpha(0.5)
            elapsed = time.time() - picking_player['picking_start_time']
            progress = min(elapsed / self.picking_time, 1.0)
            self.picking_circle.set_linewidth(2 + 3 * progress)
        else:
            self.picking_circle.set_alpha(0)
        
        # Update detection circle (show when any player is slowing down for flowers)
        detection_player = None
        min_overall_dist = float('inf')
        
        for player in self.players:
            if not player['is_picking']:
                player_x, player_y = self.get_player_position(player)
                for flower in self.flowers:
                    if not flower['picked']:
                        dist = np.sqrt((player_x - flower['x'])**2 + (player_y - flower['y'])**2)
                        if dist < min_overall_dist:
                            min_overall_dist = dist
                            detection_player = player
        
        if detection_player and min_overall_dist < self.flower_detection_distance:
            player_x, player_y = self.get_player_position(detection_player)
            self.detection_circle.center = (player_x, player_y)
            self.detection_circle.set_alpha(0.2)
        else:
            self.detection_circle.set_alpha(0)
        
        # Update status text
        active_flowers = len([f for f in self.flowers if not f['picked']])
        total_collected = sum(player['flower_count'] for player in self.players)
        
        status = f"Active Flowers: {active_flowers}\nTotal Collected: {total_collected}\nSpeed: {self.speed_multiplier:.1f}x"
        
        # Show which players are currently picking
        picking_players = [f"P{p['id']+1}" for p in self.players if p['is_picking']]
        if picking_players:
            status += f"\nPicking: {', '.join(picking_players)}"
        
        if self.paused:
            status += "\n\nPAUSED"
        self.status_text.set_text(status)
        
        # Update graph lines
        self.update_graph_display()
        
        return (*self.player_dots, *self.player_labels, self.flower_dots, self.picking_circle, self.detection_circle, self.status_text, self.controls_text, *self.graph_lines)
    
    def update_graph_data(self):
        """Update the data for the cumulative graph"""
        if self.start_time is None:
            self.start_time = time.time()
            # Record starting point (0,0) for all players
            for i in range(self.num_players):
                self.player_data_points[i].append((0, 0))
        
        current_time = time.time() - self.start_time
        
        # Only record new points when flower count changes
        for i, player in enumerate(self.players):
            current_count = player['flower_count']
            if current_count != self.last_flower_counts[i]:
                # Flower count changed, record new point
                self.player_data_points[i].append((current_time, current_count))
                self.last_flower_counts[i] = current_count
    
    def update_graph_display(self):
        """Update the graph display with current data"""
        if not any(self.player_data_points):
            return
            
        # Update each player's line
        for i, line in enumerate(self.graph_lines):
            if self.player_data_points[i]:
                # Extract times and counts from data points
                times = [point[0] for point in self.player_data_points[i]]
                counts = [point[1] for point in self.player_data_points[i]]
                line.set_data(times, counts)
        
        # Auto-scale the graph as needed
        all_times = [point[0] for data in self.player_data_points for point in data]
        all_counts = [point[1] for data in self.player_data_points for point in data]
        
        if all_times and all_counts:
            max_time = max(all_times)
            max_flowers = max(all_counts)
            
            # Expand time axis if needed
            if max_time > self.ax_graph.get_xlim()[1] * 0.8:
                self.ax_graph.set_xlim(0, max_time * 1.2)
            
            # Expand flower axis if needed  
            if max_flowers > self.ax_graph.get_ylim()[1] * 0.8:
                self.ax_graph.set_ylim(0, max_flowers * 1.2)
        
        # Update legend with speed information
        self.update_legend_with_speeds()
    
    def update_legend_with_speeds(self):
        """Update the graph legend to include player speeds, sorted by speed"""
        # Create list of (player_index, speed, speed_percent, reverse) tuples
        player_speed_info = []
        for i, player in enumerate(self.players):
            speed_percent = int((player['speed'] / self.base_player_speed) * 100)
            player_speed_info.append((i, player['speed'], speed_percent, player['reverse']))
        
        # Sort by speed (fastest first)
        player_speed_info.sort(key=lambda x: x[1], reverse=True)
        
        # Create sorted legend labels and corresponding lines
        sorted_labels = []
        sorted_lines = []
        for player_idx, speed, speed_percent, is_reverse in player_speed_info:
            if is_reverse:
                sorted_labels.append(f'Player {player_idx+1} (reverse) ({speed_percent}%)')
            else:
                sorted_labels.append(f'Player {player_idx+1} ({speed_percent}%)')
            sorted_lines.append(self.graph_lines[player_idx])
        
        # Update the legend with sorted order
        legend = self.ax_graph.legend(sorted_lines, sorted_labels, loc='upper left', fontsize=10, framealpha=0.9)
    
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