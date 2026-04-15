import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import random
import time
from delivery_backend import (
    DeliveryGraph, RouteOptimizer, VisualizationManager, 
    GeocodingHelper, RandomAddressGenerator, Location, 
    DeliveryRoute, GEOPY_AVAILABLE
)

# ============== MAP SELECTION WINDOW ==============
class MapSelectionWindow:
    def __init__(self, parent, on_location_selected):
        self.parent = parent
        self.on_location_selected = on_location_selected
        
    def open_map(self, initial_lat=28.6139, initial_lon=77.2090):
        import webbrowser
        import os
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Select Delivery Location</title>
            <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
            <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
            <style>
                body {{ margin: 0; padding: 0; }}
                #map {{ height: 100vh; width: 100%; }}
                .info-panel {{
                    position: absolute;
                    top: 20px;
                    right: 20px;
                    background: white;
                    padding: 15px;
                    border-radius: 8px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.3);
                    z-index: 1000;
                    font-family: Arial, sans-serif;
                    min-width: 250px;
                }}
                .info-panel h3 {{ margin: 0 0 10px 0; color: #2c3e50; }}
                .selected-info {{
                    background: #f0f0f0;
                    padding: 10px;
                    border-radius: 5px;
                    margin-top: 10px;
                }}
                button {{
                    background: #27ae60;
                    color: white;
                    border: none;
                    padding: 10px 15px;
                    border-radius: 5px;
                    cursor: pointer;
                    margin-top: 10px;
                    width: 100%;
                    font-size: 14px;
                }}
                button:hover {{ background: #219a52; }}
                .cancel-btn {{ background: #e74c3c; margin-top: 5px; }}
            </style>
        </head>
        <body>
            <div class="info-panel">
                <h3>🗺️ Select Delivery Location</h3>
                <p>Click anywhere on the map to select a point</p>
                <div id="selected-info" class="selected-info">
                    <strong>📍 Selected Point:</strong><br>
                    <span id="coords-display">None selected yet</span>
                </div>
                <button onclick="confirmSelection()">✅ Use Selected Location</button>
                <button onclick="cancelSelection()" class="cancel-btn">❌ Cancel</button>
            </div>
            <div id="map"></div>
            <script>
                var map = L.map('map').setView([{initial_lat}, {initial_lon}], 12);
                L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
                    attribution: '© OpenStreetMap contributors'
                }}).addTo(map);
                var selectedMarker = null;
                var currentLat = null;
                var currentLon = null;
                map.on('click', function(e) {{
                    var lat = e.latlng.lat;
                    var lng = e.latlng.lng;
                    if (selectedMarker) map.removeLayer(selectedMarker);
                    selectedMarker = L.marker([lat, lng]).addTo(map);
                    currentLat = lat;
                    currentLon = lng;
                    document.getElementById('coords-display').innerHTML = 
                        `Latitude: ${{lat.toFixed(6)}}<br>Longitude: ${{lng.toFixed(6)}}`;
                    selectedMarker.bindPopup(`Selected Location<br>Lat: ${{lat.toFixed(6)}}<br>Lon: ${{lng.toFixed(6)}}`).openPopup();
                }});
                function confirmSelection() {{
                    if (currentLat && currentLon) {{
                        window.location.href = `confirm://${{currentLat}}/${{currentLon}}`;
                    }} else {{
                        alert('Please click on the map first!');
                    }}
                }}
                function cancelSelection() {{ window.location.href = 'cancel://'; }}
            </script>
        </body>
        </html>
        """
        map_file = "temp_map_selection.html"
        with open(map_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        webbrowser.open(f'file://{os.path.abspath(map_file)}')
        self.show_coordinate_dialog()
    
    def show_coordinate_dialog(self):
        dialog = tk.Toplevel(self.parent)
        dialog.title("Map Selection")
        dialog.geometry("450x250")
        dialog.configure(bg='#f0f0f0')
        tk.Label(dialog, text="🗺️ Map Location Selection", font=("Arial", 14, "bold"), 
                bg='#f0f0f0').pack(pady=10)
        tk.Label(dialog, text="Enter coordinates from map selection:", bg='#f0f0f0').pack()
        coord_frame = tk.Frame(dialog, bg='#f0f0f0')
        coord_frame.pack(pady=10)
        tk.Label(coord_frame, text="Latitude:", bg='#f0f0f0', font=("Arial", 10)).pack(side=tk.LEFT, padx=5)
        lat_var = tk.StringVar()
        tk.Entry(coord_frame, textvariable=lat_var, width=15).pack(side=tk.LEFT, padx=5)
        tk.Label(coord_frame, text="Longitude:", bg='#f0f0f0', font=("Arial", 10)).pack(side=tk.LEFT, padx=5)
        lon_var = tk.StringVar()
        tk.Entry(coord_frame, textvariable=lon_var, width=15).pack(side=tk.LEFT, padx=5)
        def use_location():
            try:
                lat = float(lat_var.get())
                lon = float(lon_var.get())
                dialog.destroy()
                self.on_location_selected(lat, lon)
            except ValueError:
                messagebox.showerror("Error", "Please enter valid coordinates!")
        tk.Button(dialog, text="✅ Use Selected Location", command=use_location,
                 bg='#27ae60', fg='white', font=("Arial", 10, "bold")).pack(pady=10)

# ============== MAIN APPLICATION ==============
class DeliveryOptimizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Delivery Route Optimization System - A* & Best-First Search")
        self.root.geometry("1400x900")
        self.root.configure(bg='#f0f0f0')
        
        self.graph = DeliveryGraph()
        self.optimizer = RouteOptimizer(self.graph)
        self.visualizer = VisualizationManager(self.graph)
        self.geocoder = GeocodingHelper()
        self.map_selector = MapSelectionWindow(self, self.on_map_location_selected)
        self.selected_locations = []
        self.location_counter = 10
        
        self.setup_gui()
        self.refresh_location_list()
        self.update_starting_point_display()
    
    def on_map_location_selected(self, lat, lon):
        dialog = tk.Toplevel(self.root)
        dialog.title("New Location from Map")
        dialog.geometry("450x450")
        dialog.configure(bg='#f0f0f0')
        tk.Label(dialog, text="📍 New Location Details", font=("Arial", 14, "bold"), 
                bg='#f0f0f0').pack(pady=10)
        tk.Label(dialog, text="Location Name:", bg='#f0f0f0', font=("Arial", 10)).pack(anchor=tk.W, padx=20)
        name_var = tk.StringVar()
        name_var.set(f"Location_{self.location_counter}")
        tk.Entry(dialog, textvariable=name_var, width=30).pack(pady=5, padx=20)
        coord_text = f"📍 Latitude: {lat:.6f}\n📍 Longitude: {lon:.6f}"
        tk.Label(dialog, text=coord_text, bg='#f0f0f0', font=("Courier", 10), fg='blue').pack(pady=10)
        tk.Label(dialog, text="Priority:", bg='#f0f0f0').pack(anchor=tk.W, padx=20)
        priority_var = tk.IntVar(value=1)
        priority_frame = tk.Frame(dialog, bg='#f0f0f0')
        priority_frame.pack()
        tk.Radiobutton(priority_frame, text="Normal", variable=priority_var, value=1, bg='#f0f0f0').pack(side=tk.LEFT, padx=10)
        tk.Radiobutton(priority_frame, text="High", variable=priority_var, value=2, bg='#f0f0f0').pack(side=tk.LEFT, padx=10)
        tk.Radiobutton(priority_frame, text="Urgent", variable=priority_var, value=3, bg='#f0f0f0').pack(side=tk.LEFT, padx=10)
        tk.Label(dialog, text="Delivery Time (minutes):", bg='#f0f0f0').pack(anchor=tk.W, padx=20)
        time_var = tk.IntVar(value=5)
        tk.Scale(dialog, from_=1, to=30, orient=tk.HORIZONTAL, variable=time_var, length=350, bg='#f0f0f0').pack()
        
        set_as_start = tk.BooleanVar(value=False)
        tk.Checkbutton(dialog, text="📍 Set as starting point", variable=set_as_start, 
                      bg='#f0f0f0', font=("Arial", 10)).pack(pady=10)
        
        def save_location():
            name = name_var.get().strip()
            if not name:
                messagebox.showerror("Error", "Enter a location name!")
                return
            if name in self.graph.get_all_nodes():
                messagebox.showerror("Error", "Name already exists!")
                return
            location = Location(name=name, lat=lat, lon=lon, address=f"Map selected", 
                               delivery_time=time_var.get(), priority=priority_var.get(),
                               is_starting_point=set_as_start.get())
            success, msg = self.graph.add_location(location)
            if success:
                if set_as_start.get():
                    self.graph.set_starting_point(name)
                self.location_counter += 1
                messagebox.showinfo("Success", msg)
                self.refresh_location_list()
                self.update_starting_point_display()
                dialog.destroy()
        tk.Button(dialog, text="💾 Save Location", command=save_location,
                 bg='#27ae60', fg='white', font=("Arial", 10, "bold"), height=2).pack(pady=20, fill=tk.X, padx=20)
    
    def setup_gui(self):
        # Title Frame
        title_frame = tk.Frame(self.root, bg='#2c3e50', height=100)
        title_frame.pack(fill=tk.X)
        title_frame.pack_propagate(False)
        tk.Label(title_frame, text="🚚 Delivery Route Optimization System - A* & Best-First Search", 
                font=("Arial", 20, "bold"), bg='#2c3e50', fg='white').pack(pady=10)
        tk.Label(title_frame, text="Multi-Select | Map Selection | Random Generator | A* | Best-First Search | Animations | Maps",
                font=("Arial", 10), bg='#2c3e50', fg='#ecf0f1').pack()
        
        # Main Paned Window
        main_paned = tk.PanedWindow(self.root, orient=tk.HORIZONTAL, bg='#f0f0f0')
        main_paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # LEFT PANEL
        left_frame = tk.Frame(main_paned, bg='#f0f0f0')
        main_paned.add(left_frame, width=550)
        
        # Location Management Frame
        loc_mgmt_frame = tk.LabelFrame(left_frame, text="📍 Location Management (Unlimited)", 
                                       font=("Arial", 12, "bold"), bg='#f0f0f0', padx=10, pady=10)
        loc_mgmt_frame.pack(fill=tk.BOTH, expand=True)
        
        # Starting Point Display and Controls
        start_frame = tk.Frame(loc_mgmt_frame, bg='#fff3cd', relief=tk.RIDGE, bd=2)
        start_frame.pack(fill=tk.X, pady=5)
        
        self.starting_point_label = tk.Label(start_frame, text="📍 Current Starting Point: HQ", 
                                             bg='#fff3cd', fg='#856404', font=("Arial", 10, "bold"))
        self.starting_point_label.pack(side=tk.LEFT, padx=10, pady=5)
        
        tk.Button(start_frame, text="⭐ Set Selected as Start", command=self.set_selected_as_start,
                 bg='#f39c12', fg='white', font=("Arial", 9, "bold")).pack(side=tk.RIGHT, padx=5, pady=5)
        tk.Button(start_frame, text="🔄 Reset to Defaults", command=self.reset_to_defaults,
                 bg='#3498db', fg='white', font=("Arial", 9, "bold")).pack(side=tk.RIGHT, padx=5, pady=5)
        
        # Map Selection Button
        tk.Button(loc_mgmt_frame, text="🗺️ SELECT FROM MAP", command=self.open_map_selector,
                 font=("Arial", 12, "bold"), bg='#3498db', fg='white', height=2).pack(fill=tk.X, pady=5)
        
        # Address Geocoding Section
        if GEOPY_AVAILABLE:
            addr_frame = tk.LabelFrame(loc_mgmt_frame, text="📍 Add by Address", font=("Arial", 10, "bold"), bg='#f0f0f0')
            addr_frame.pack(fill=tk.X, pady=5)
            addr_entry_frame = tk.Frame(addr_frame, bg='#f0f0f0')
            addr_entry_frame.pack(fill=tk.X, pady=5)
            tk.Label(addr_entry_frame, text="Address:", bg='#f0f0f0').pack(side=tk.LEFT, padx=5)
            self.address_var = tk.StringVar()
            tk.Entry(addr_entry_frame, textvariable=self.address_var, width=35).pack(side=tk.LEFT, padx=5)
            tk.Button(addr_frame, text="🔍 Geocode & Add", command=self.add_location_by_address,
                     bg='#9b59b6', fg='white').pack(fill=tk.X, pady=5)
        
        # Random Generator Frame
        random_frame = tk.LabelFrame(loc_mgmt_frame, text="🎲 Random Location Generator", 
                                     font=("Arial", 10, "bold"), bg='#f0f0f0')
        random_frame.pack(fill=tk.X, pady=5)
        random_controls = tk.Frame(random_frame, bg='#f0f0f0')
        random_controls.pack(pady=5)
        tk.Label(random_controls, text="Count:", bg='#f0f0f0').pack(side=tk.LEFT, padx=5)
        self.random_count_var = tk.StringVar(value="5")
        tk.Spinbox(random_controls, from_=1, to=100, textvariable=self.random_count_var, width=8).pack(side=tk.LEFT, padx=5)
        tk.Button(random_controls, text="🎲 Generate", command=self.generate_random_locations_wrapper,
                 bg='#9b59b6', fg='white').pack(side=tk.LEFT, padx=5)
        tk.Button(random_controls, text="🎯 Generate 20", command=lambda: self.generate_random_locations_wrapper(20),
                 bg='#e67e22', fg='white').pack(side=tk.LEFT, padx=5)
        
        # Manual Entry Section
        manual_frame = tk.LabelFrame(loc_mgmt_frame, text="✏️ Manual Entry", font=("Arial", 10, "bold"), bg='#f0f0f0')
        manual_frame.pack(fill=tk.X, pady=5)
        name_frame = tk.Frame(manual_frame, bg='#f0f0f0')
        name_frame.pack(fill=tk.X, pady=2)
        tk.Label(name_frame, text="Name:", width=8, anchor=tk.W, bg='#f0f0f0').pack(side=tk.LEFT)
        self.location_name_var = tk.StringVar()
        tk.Entry(name_frame, textvariable=self.location_name_var, width=25).pack(side=tk.LEFT, padx=5)
        coord_frame = tk.Frame(manual_frame, bg='#f0f0f0')
        coord_frame.pack(fill=tk.X, pady=2)
        tk.Label(coord_frame, text="Coords:", width=8, anchor=tk.W, bg='#f0f0f0').pack(side=tk.LEFT)
        self.location_lat_var = tk.StringVar()
        self.location_lon_var = tk.StringVar()
        tk.Entry(coord_frame, textvariable=self.location_lat_var, width=15).pack(side=tk.LEFT, padx=2)
        tk.Entry(coord_frame, textvariable=self.location_lon_var, width=15).pack(side=tk.LEFT, padx=2)
        priority_frame = tk.Frame(manual_frame, bg='#f0f0f0')
        priority_frame.pack(fill=tk.X, pady=2)
        tk.Label(priority_frame, text="Priority:", width=8, anchor=tk.W, bg='#f0f0f0').pack(side=tk.LEFT)
        self.priority_var = tk.IntVar(value=1)
        tk.Radiobutton(priority_frame, text="Normal", variable=self.priority_var, value=1, bg='#f0f0f0').pack(side=tk.LEFT)
        tk.Radiobutton(priority_frame, text="High", variable=self.priority_var, value=2, bg='#f0f0f0').pack(side=tk.LEFT)
        tk.Radiobutton(priority_frame, text="Urgent", variable=self.priority_var, value=3, bg='#f0f0f0').pack(side=tk.LEFT)
        time_frame = tk.Frame(manual_frame, bg='#f0f0f0')
        time_frame.pack(fill=tk.X, pady=2)
        tk.Label(time_frame, text="Time:", width=8, anchor=tk.W, bg='#f0f0f0').pack(side=tk.LEFT)
        self.delivery_time_var = tk.IntVar(value=5)
        tk.Scale(time_frame, from_=1, to=30, orient=tk.HORIZONTAL, variable=self.delivery_time_var, length=200, bg='#f0f0f0').pack(side=tk.LEFT)
        tk.Label(time_frame, textvariable=self.delivery_time_var, bg='#f0f0f0', width=3).pack(side=tk.LEFT)
        tk.Label(time_frame, text="min", bg='#f0f0f0').pack(side=tk.LEFT)
        
        self.set_as_start_var = tk.BooleanVar(value=False)
        tk.Checkbutton(manual_frame, text="📍 Set as starting point", variable=self.set_as_start_var,
                      bg='#f0f0f0', font=("Arial", 9)).pack(pady=5)
        
        tk.Button(manual_frame, text="➕ Add Location", command=self.add_location_by_coords,
                 bg='#27ae60', fg='white', font=("Arial", 10, "bold")).pack(fill=tk.X, pady=5)
        
        # Location List with Checkboxes
        list_frame = tk.LabelFrame(loc_mgmt_frame, text="Available Locations (Check to select)", 
                                   font=("Arial", 10, "bold"), bg='#f0f0f0')
        list_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        tree_container = tk.Frame(list_frame, bg='#f0f0f0')
        tree_container.pack(fill=tk.BOTH, expand=True)
        scrollbar_y = tk.Scrollbar(tree_container)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        scrollbar_x = tk.Scrollbar(tree_container, orient=tk.HORIZONTAL)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        columns = ('Name', 'Latitude', 'Longitude', 'Priority', 'Time', 'Type')
        self.location_tree = ttk.Treeview(tree_container, columns=columns, show='tree headings',
                                          yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set, height=12)
        self.location_tree.heading('#0', text='Select')
        self.location_tree.column('#0', width=60, anchor='center')
        for col in columns:
            self.location_tree.heading(col, text=col)
            self.location_tree.column(col, width=90, anchor='center')
        self.location_tree.pack(fill=tk.BOTH, expand=True)
        scrollbar_y.config(command=self.location_tree.yview)
        scrollbar_x.config(command=self.location_tree.xview)
        self.checkbox_states = {}
        self.location_tree.bind('<Button-1>', self.on_tree_click)
        
        # Selection Buttons
        select_frame = tk.Frame(list_frame, bg='#f0f0f0')
        select_frame.pack(fill=tk.X, pady=5)
        tk.Button(select_frame, text="☑ Select All", command=self.select_all, bg='#27ae60', fg='white').pack(side=tk.LEFT, padx=2)
        tk.Button(select_frame, text="☐ Deselect All", command=self.deselect_all, bg='#e74c3c', fg='white').pack(side=tk.LEFT, padx=2)
        tk.Button(select_frame, text="⭐ High Priority", command=lambda: self.select_by_priority(2), bg='#f39c12', fg='white').pack(side=tk.LEFT, padx=2)
        tk.Button(select_frame, text="🚨 Urgent", command=lambda: self.select_by_priority(3), bg='#e74c3c', fg='white').pack(side=tk.LEFT, padx=2)
        tk.Button(select_frame, text="🏠 Default Only", command=self.select_default_only, bg='#3498db', fg='white').pack(side=tk.LEFT, padx=2)
        
        # Action Buttons
        action_frame = tk.Frame(list_frame, bg='#f0f0f0')
        action_frame.pack(fill=tk.X, pady=5)
        tk.Button(action_frame, text="➕ Add Selected to Route", command=self.add_selected_to_route,
                 bg='#3498db', fg='white').pack(side=tk.LEFT, padx=2)
        tk.Button(action_frame, text="🗑️ Delete Selected", command=self.delete_selected_locations,
                 bg='#e74c3c', fg='white').pack(side=tk.LEFT, padx=2)
        tk.Button(action_frame, text="🗑️ Delete All", command=self.delete_all_locations,
                 bg='#c0392b', fg='white').pack(side=tk.LEFT, padx=2)
        tk.Button(action_frame, text="🔄 Refresh", command=self.refresh_location_list,
                 bg='#95a5a6', fg='white').pack(side=tk.LEFT, padx=2)
        tk.Button(action_frame, text="📊 Statistics", command=self.show_statistics,
                 bg='#1abc9c', fg='white').pack(side=tk.LEFT, padx=2)
        
        # RIGHT PANEL
        right_frame = tk.Frame(main_paned, bg='#f0f0f0')
        main_paned.add(right_frame, width=700)
        
        # Algorithm Selection
        algo_frame = tk.LabelFrame(right_frame, text="⚙️ Algorithm Selection", 
                                   font=("Arial", 12, "bold"), bg='#f0f0f0', padx=10, pady=5)
        algo_frame.pack(fill=tk.X, pady=(0, 10))
        self.algorithm_var = tk.StringVar(value="astar_multi")
        algo_options = [("A* Multi-Stop", "astar_multi"), ("Best-First Greedy", "best_first"), ("Compare Both", "compare")]
        for text, value in algo_options:
            tk.Radiobutton(algo_frame, text=text, variable=self.algorithm_var, value=value, bg='#f0f0f0').pack(side=tk.LEFT, padx=10)
        
        # Route Planning Frame
        route_frame = tk.LabelFrame(right_frame, text="📋 Route Planning", 
                                    font=("Arial", 12, "bold"), bg='#f0f0f0', padx=10, pady=10)
        route_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        tk.Label(route_frame, text="Selected Delivery Points (in order):", font=("Arial", 10), bg='#f0f0f0').pack(anchor=tk.W)
        self.selected_listbox = tk.Listbox(route_frame, height=8, selectmode=tk.SINGLE, font=("Arial", 10))
        self.selected_listbox.pack(fill=tk.BOTH, expand=True, pady=5)
        listbox_scrollbar = tk.Scrollbar(route_frame, orient=tk.VERTICAL, command=self.selected_listbox.yview)
        listbox_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.selected_listbox.configure(yscrollcommand=listbox_scrollbar.set)
        
        route_btn_frame = tk.Frame(route_frame, bg='#f0f0f0')
        route_btn_frame.pack(fill=tk.X, pady=5)
        tk.Button(route_btn_frame, text="⬆️ Move Up", command=self.move_up, bg='#3498db', fg='white').pack(side=tk.LEFT, padx=2)
        tk.Button(route_btn_frame, text="⬇️ Move Down", command=self.move_down, bg='#3498db', fg='white').pack(side=tk.LEFT, padx=2)
        tk.Button(route_btn_frame, text="❌ Remove", command=self.remove_selected, bg='#e74c3c', fg='white').pack(side=tk.LEFT, padx=2)
        tk.Button(route_btn_frame, text="🗑️ Clear All", command=self.clear_route, bg='#95a5a6', fg='white').pack(side=tk.LEFT, padx=2)
        
        quick_frame = tk.Frame(route_frame, bg='#f0f0f0')
        quick_frame.pack(fill=tk.X, pady=5)
        tk.Button(quick_frame, text="Add All Locations", command=self.add_all_locations, bg='#9b59b6', fg='white').pack(side=tk.LEFT, padx=2)
        tk.Button(quick_frame, text="Add Selected from List", command=self.add_selected_to_route, bg='#e67e22', fg='white').pack(side=tk.LEFT, padx=2)
        tk.Button(quick_frame, text="Add Random 5", command=self.add_random_locations, bg='#1abc9c', fg='white').pack(side=tk.LEFT, padx=2)
        
        # Optimization button
        tk.Button(route_frame, text="🚀 OPTIMIZE ROUTE", command=self.optimize_route,
                 font=("Arial", 14, "bold"), bg='#27ae60', fg='white', height=2).pack(fill=tk.X, pady=10)
        
        # Visualization Buttons
        viz_frame = tk.Frame(route_frame, bg='#f0f0f0')
        viz_frame.pack(fill=tk.X, pady=5)
        tk.Button(viz_frame, text="🗺️ Show Interactive Map", command=self.show_map,
                 bg='#3498db', fg='white').pack(side=tk.LEFT, padx=2)
        tk.Button(viz_frame, text="🎬 Animate Route", command=self.animate_route,
                 bg='#9b59b6', fg='white').pack(side=tk.LEFT, padx=2)
        
        # Results Frame
        results_frame = tk.LabelFrame(right_frame, text="📊 Results", 
                                      font=("Arial", 12, "bold"), bg='#f0f0f0', padx=10, pady=10)
        results_frame.pack(fill=tk.BOTH, expand=True)
        text_frame = tk.Frame(results_frame, bg='#f0f0f0')
        text_frame.pack(fill=tk.BOTH, expand=True)
        scrollbar = tk.Scrollbar(text_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.results_text = tk.Text(text_frame, wrap=tk.WORD, yscrollcommand=scrollbar.set, font=("Courier", 10), height=12)
        self.results_text.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.results_text.yview)
        
        # Status bar
        self.status_var = tk.StringVar(value="✅ Ready - Using A* and Best-First Search algorithms")
        status_bar = tk.Label(self.root, textvariable=self.status_var, bd=1, relief=tk.SUNKEN, anchor=tk.W,
                             font=("Arial", 9), bg='#ecf0f1')
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def update_starting_point_display(self):
        start_point = self.graph.get_starting_point()
        if start_point:
            self.starting_point_label.config(text=f"📍 Current Starting Point: {start_point}")
        else:
            self.starting_point_label.config(text="📍 No starting point set")
    
    def set_selected_as_start(self):
        selection = self.location_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a location from the list first!")
            return
        
        item = self.location_tree.item(selection[0])
        values = item['values']
        if not values:
            messagebox.showerror("Error", "Could not get location name!")
            return
        
        name = values[0]
        success, msg = self.graph.set_starting_point(name)
        if success:
            messagebox.showinfo("Success", msg)
            self.refresh_location_list()
            self.update_starting_point_display()
            self.status_var.set(f"✅ {msg}")
        else:
            messagebox.showerror("Error", msg)
    
    def reset_to_defaults(self):
        if messagebox.askyesno("Confirm Reset", 
            "This will delete ALL custom locations and reset to default locations.\n\n"
            "Current starting point will be reset to HQ.\n\n"
            "Are you sure?"):
            success, msg = self.graph.reset_to_defaults()
            self.refresh_location_list()
            self.selected_locations.clear()
            self.update_selected_listbox()
            self.update_starting_point_display()
            messagebox.showinfo("Success", msg)
            self.status_var.set(msg)
    
    def open_map_selector(self):
        self.map_selector.open_map()
    
    def add_location_by_address(self):
        if not GEOPY_AVAILABLE:
            messagebox.showerror("Error", "Geopy not installed. Run: pip install geopy")
            return
        address = self.address_var.get().strip()
        if not address:
            messagebox.showerror("Error", "Enter an address!")
            return
        self.status_var.set(f"🔍 Geocoding: {address}...")
        self.root.update()
        lat, lon, result = self.geocoder.address_to_coords(address)
        if lat and lon:
            name = simpledialog.askstring("Location Name", "Enter a name for this location:")
            if name:
                set_as_start = messagebox.askyesno("Starting Point", "Set this location as starting point?")
                location = Location(name=name, lat=lat, lon=lon, address=result,
                                   delivery_time=self.delivery_time_var.get(), 
                                   priority=self.priority_var.get(),
                                   is_starting_point=set_as_start)
                success, msg = self.graph.add_location(location)
                if success:
                    if set_as_start:
                        self.graph.set_starting_point(name)
                    self.refresh_location_list()
                    self.update_starting_point_display()
                    self.status_var.set(f"✅ Added {name}")
                    messagebox.showinfo("Success", msg)
                else:
                    messagebox.showerror("Error", msg)
        else:
            messagebox.showerror("Error", f"Could not find address: {result}")
    
    def generate_random_locations_wrapper(self, count=None):
        if count is None:
            try:
                count = int(self.random_count_var.get())
            except:
                count = 5
        generated = 0
        for i in range(count):
            name = f"Random_{self.location_counter}"
            lat, lon = RandomAddressGenerator.generate_random_coordinates()
            address = RandomAddressGenerator.generate_random_address()
            priority = RandomAddressGenerator.generate_random_priority()
            delivery_time = RandomAddressGenerator.generate_random_delivery_time()
            location = Location(name=name, lat=lat, lon=lon, address=address,
                               delivery_time=delivery_time, priority=priority)
            success, _ = self.graph.add_location(location)
            if success:
                generated += 1
                self.location_counter += 1
        self.refresh_location_list()
        self.status_var.set(f"✅ Generated {generated} random locations!")
        messagebox.showinfo("Success", f"✅ {generated} random locations added!")
    
    def on_tree_click(self, event):
        region = self.location_tree.identify_region(event.x, event.y)
        if region == "tree":
            item = self.location_tree.identify_row(event.y)
            if item:
                self.toggle_checkbox(item)
    
    def toggle_checkbox(self, item):
        current = self.checkbox_states.get(item, False)
        self.checkbox_states[item] = not current
        item_text = self.location_tree.item(item, 'text')
        if self.checkbox_states[item]:
            new_text = '✓ ' + item_text.lstrip('✓ ').lstrip('☐ ').lstrip('☑ ')
        else:
            new_text = '☐ ' + item_text.lstrip('✓ ').lstrip('☐ ').lstrip('☑ ')
        self.location_tree.item(item, text=new_text)
    
    def select_all(self):
        for item in self.location_tree.get_children():
            if not self.checkbox_states.get(item, False):
                self.toggle_checkbox(item)
    
    def deselect_all(self):
        for item in self.location_tree.get_children():
            if self.checkbox_states.get(item, False):
                self.toggle_checkbox(item)
    
    def select_by_priority(self, priority):
        for item in self.location_tree.get_children():
            values = self.location_tree.item(item, 'values')
            if values and len(values) >= 4:
                priority_text = values[3]
                item_priority = 1 if 'Normal' in priority_text else (2 if 'High' in priority_text else 3)
                if item_priority == priority and not self.checkbox_states.get(item, False):
                    self.toggle_checkbox(item)
    
    def select_default_only(self):
        for item in self.location_tree.get_children():
            values = self.location_tree.item(item, 'values')
            if values and len(values) >= 6:
                loc_type = values[5]
                if loc_type == 'Default' and not self.checkbox_states.get(item, False):
                    self.toggle_checkbox(item)
    
    def add_selected_to_route(self):
        selected_names = []
        for item, state in self.checkbox_states.items():
            if state:
                item_text = self.location_tree.item(item, 'text')
                name = item_text
                for prefix in ['✓ ', '☐ ', '☑ ']:
                    name = name.replace(prefix, '')
                selected_names.append(name.strip())
        if not selected_names:
            messagebox.showwarning("Warning", "No locations selected!")
            return
        added = 0
        for name in selected_names:
            if name not in self.selected_locations:
                self.selected_locations.append(name)
                added += 1
        self.update_selected_listbox()
        self.status_var.set(f"✅ Added {added} locations to route")
    
    def delete_selected_locations(self):
        selected_items = []
        for item, state in self.checkbox_states.items():
            if state:
                item_text = self.location_tree.item(item, 'text')
                name = item_text
                for prefix in ['✓ ', '☐ ', '☑ ']:
                    name = name.replace(prefix, '')
                selected_items.append((item, name.strip()))
        if not selected_items:
            messagebox.showwarning("Warning", "No locations selected!")
            return
        if messagebox.askyesno("Confirm Delete", f"Delete {len(selected_items)} location(s)?"):
            deleted = 0
            for item, name in selected_items:
                success, _ = self.graph.remove_location(name)
                if success:
                    self.location_tree.delete(item)
                    self.checkbox_states.pop(item, None)
                    if name in self.selected_locations:
                        self.selected_locations.remove(name)
                    deleted += 1
            self.refresh_location_list()
            self.update_selected_listbox()
            self.update_starting_point_display()
            self.status_var.set(f"🗑️ Deleted {deleted} location(s)")
    
    def delete_all_locations(self):
        if messagebox.askyesno("⚠️ DANGER ZONE", "Delete ALL locations? This cannot be undone!"):
            for name in list(self.graph.locations.keys()):
                self.graph.remove_location(name)
            self.refresh_location_list()
            self.selected_locations.clear()
            self.update_selected_listbox()
            self.update_starting_point_display()
            self.status_var.set("🗑️ Deleted ALL locations")
    
    def show_statistics(self):
        stats = self.graph.get_statistics()
        stats_text = f"📊 STATISTICS\n{'='*40}\nTotal: {stats['total']}\nDefault: {stats['default']}\nCustom: {stats['custom']}\nStarting Point: {stats['starting_point']}\n\nPriority:\n• Normal: {stats['priorities']['Normal']}\n• High: {stats['priorities']['High']}\n• Urgent: {stats['priorities']['Urgent']}\n\nAvg Time: {stats['avg_time']:.1f} min"
        messagebox.showinfo("Statistics", stats_text)
    
    def add_location_by_coords(self):
        name = self.location_name_var.get().strip()
        try:
            lat = float(self.location_lat_var.get().strip())
            lon = float(self.location_lon_var.get().strip())
            if not name:
                messagebox.showerror("Error", "Enter a name!")
                return
            if name in self.graph.get_all_nodes():
                messagebox.showerror("Error", "Name exists!")
                return
            location = Location(name=name, lat=lat, lon=lon, address=f"({lat}, {lon})",
                               delivery_time=self.delivery_time_var.get(), 
                               priority=self.priority_var.get(),
                               is_starting_point=self.set_as_start_var.get())
            success, msg = self.graph.add_location(location)
            if success:
                if self.set_as_start_var.get():
                    self.graph.set_starting_point(name)
                self.location_name_var.set("")
                self.location_lat_var.set("")
                self.location_lon_var.set("")
                self.set_as_start_var.set(False)
                self.refresh_location_list()
                self.update_starting_point_display()
                messagebox.showinfo("Success", msg)
        except ValueError:
            messagebox.showerror("Error", "Invalid coordinates!")
    
    def refresh_location_list(self):
        for item in self.location_tree.get_children():
            self.location_tree.delete(item)
        self.checkbox_states.clear()
        for name, loc in sorted(self.graph.locations.items()):
            priority_text = {1: "Normal", 2: "High", 3: "Urgent"}.get(loc.priority, "Normal")
            loc_type = "Default" if loc.is_default else "Custom"
            display_name = f"⭐ {name}" if loc.is_starting_point else name
            item = self.location_tree.insert('', 'end', text='☐ ' + display_name,
                values=(name, f"{loc.lat:.4f}", f"{loc.lon:.4f}", priority_text, f"{loc.delivery_time} min", loc_type))
            self.checkbox_states[item] = False
    
    def update_selected_listbox(self):
        self.selected_listbox.delete(0, tk.END)
        for i, loc in enumerate(self.selected_locations, 1):
            location_obj = self.graph.get_location(loc)
            if location_obj:
                priority_symbol = {1: "📦", 2: "⭐", 3: "🚨"}.get(location_obj.priority, "📦")
                start_symbol = "📍 " if location_obj.is_starting_point else ""
                self.selected_listbox.insert(tk.END, f"{i:2d}. {priority_symbol} {start_symbol}{loc}")
    
    def move_up(self):
        selection = self.selected_listbox.curselection()
        if selection and selection[0] > 0:
            idx = selection[0]
            self.selected_locations[idx], self.selected_locations[idx-1] = self.selected_locations[idx-1], self.selected_locations[idx]
            self.update_selected_listbox()
            self.selected_listbox.selection_set(idx-1)
    
    def move_down(self):
        selection = self.selected_listbox.curselection()
        if selection and selection[0] < len(self.selected_locations) - 1:
            idx = selection[0]
            self.selected_locations[idx], self.selected_locations[idx+1] = self.selected_locations[idx+1], self.selected_locations[idx]
            self.update_selected_listbox()
            self.selected_listbox.selection_set(idx+1)
    
    def remove_selected(self):
        selection = self.selected_listbox.curselection()
        if selection:
            removed = self.selected_locations.pop(selection[0])
            self.update_selected_listbox()
            self.status_var.set(f"❌ Removed {removed}")
    
    def clear_route(self):
        self.selected_locations.clear()
        self.update_selected_listbox()
        self.results_text.delete(1.0, tk.END)
    
    def add_all_locations(self):
        self.selected_locations = self.graph.get_all_nodes().copy()
        self.update_selected_listbox()
    
    def add_random_locations(self):
        available = [loc for loc in self.graph.get_all_nodes() if loc not in self.selected_locations]
        random_locs = random.sample(available, min(5, len(available)))
        self.selected_locations.extend(random_locs)
        self.update_selected_listbox()
    
    def optimize_route(self):
        if len(self.selected_locations) < 2:
            messagebox.showwarning("Warning", "Add at least 2 locations!")
            return
        
        self.status_var.set("🔄 Optimizing...")
        self.root.update()
        
        try:
            self.results_text.delete(1.0, tk.END)
            algorithm = self.algorithm_var.get()
            
            if algorithm == "compare":
                self.results_text.insert(tk.END, "="*70 + "\n")
                self.results_text.insert(tk.END, "📊 ALGORITHM COMPARISON: A* vs Best-First Search\n")
                self.results_text.insert(tk.END, "="*70 + "\n\n")
                
                start_time = time.time()
                astar_route, astar_distance = self.optimizer.a_star_multi_stop(self.selected_locations)
                astar_time = time.time() - start_time
                
                route1 = DeliveryRoute(astar_route)
                route1.calculate_metrics(self.graph)
                
                self.results_text.insert(tk.END, "🔍 A* MULTI-STOP ALGORITHM\n")
                self.results_text.insert(tk.END, "-"*50 + "\n")
                self.results_text.insert(tk.END, f"Distance: {route1.total_distance:.1f} km\n")
                self.results_text.insert(tk.END, f"Time: {route1.total_time:.0f} min\n")
                self.results_text.insert(tk.END, f"Cost: ₹{route1.total_cost:.0f}\n")
                self.results_text.insert(tk.END, f"Computation: {astar_time*1000:.2f} ms\n\n")
                
                start_time = time.time()
                bestfirst_route, bestfirst_distance = self.optimizer.greedy_multi_stop(self.selected_locations)
                bestfirst_time = time.time() - start_time
                
                route2 = DeliveryRoute(bestfirst_route)
                route2.calculate_metrics(self.graph)
                
                self.results_text.insert(tk.END, "🎯 BEST-FIRST GREEDY ALGORITHM\n")
                self.results_text.insert(tk.END, "-"*50 + "\n")
                self.results_text.insert(tk.END, f"Distance: {route2.total_distance:.1f} km\n")
                self.results_text.insert(tk.END, f"Time: {route2.total_time:.0f} min\n")
                self.results_text.insert(tk.END, f"Cost: ₹{route2.total_cost:.0f}\n")
                self.results_text.insert(tk.END, f"Computation: {bestfirst_time*1000:.2f} ms\n\n")
                
                self.results_text.insert(tk.END, "💡 RECOMMENDATION\n")
                self.results_text.insert(tk.END, "-"*50 + "\n")
                if route1.total_distance < route2.total_distance:
                    self.results_text.insert(tk.END, "✅ A* Multi-Stop provides a shorter route (better for fuel efficiency)\n")
                else:
                    self.results_text.insert(tk.END, "✅ Best-First Greedy provides a shorter route\n")
                
                if astar_time < bestfirst_time:
                    self.results_text.insert(tk.END, "✅ A* Multi-Stop is faster to compute\n")
                else:
                    self.results_text.insert(tk.END, "✅ Best-First Greedy is faster to compute\n")
                
                self.last_optimized_route = astar_route
                
            elif algorithm == "astar_multi":
                astar_route, astar_distance = self.optimizer.a_star_multi_stop(self.selected_locations)
                route = DeliveryRoute(astar_route)
                route.calculate_metrics(self.graph)
                
                self.results_text.insert(tk.END, "="*60 + "\n")
                self.results_text.insert(tk.END, "🔍 A* MULTI-STOP ALGORITHM RESULTS\n")
                self.results_text.insert(tk.END, "="*60 + "\n")
                self.results_text.insert(tk.END, f"Stops: {len(astar_route)}\n")
                self.results_text.insert(tk.END, f"Distance: {route.total_distance:.1f} km\n")
                self.results_text.insert(tk.END, f"Time: {route.total_time:.0f} min\n")
                self.results_text.insert(tk.END, f"Cost: ₹{route.total_cost:.0f}\n\n")
                self.results_text.insert(tk.END, "Route:\n")
                for i, s in enumerate(astar_route, 1):
                    loc = self.graph.get_location(s)
                    start_marker = "📍 " if loc and loc.is_starting_point else ""
                    self.results_text.insert(tk.END, f"{i}. {start_marker}{s}\n")
                
                self.last_optimized_route = astar_route
                
            else:
                bestfirst_route, bestfirst_distance = self.optimizer.greedy_multi_stop(self.selected_locations)
                route = DeliveryRoute(bestfirst_route)
                route.calculate_metrics(self.graph)
                
                self.results_text.insert(tk.END, "="*60 + "\n")
                self.results_text.insert(tk.END, "🎯 BEST-FIRST GREEDY ALGORITHM RESULTS\n")
                self.results_text.insert(tk.END, "="*60 + "\n")
                self.results_text.insert(tk.END, f"Stops: {len(bestfirst_route)}\n")
                self.results_text.insert(tk.END, f"Distance: {route.total_distance:.1f} km\n")
                self.results_text.insert(tk.END, f"Time: {route.total_time:.0f} min\n")
                self.results_text.insert(tk.END, f"Cost: ₹{route.total_cost:.0f}\n\n")
                self.results_text.insert(tk.END, "Route:\n")
                for i, s in enumerate(bestfirst_route, 1):
                    loc = self.graph.get_location(s)
                    start_marker = "📍 " if loc and loc.is_starting_point else ""
                    self.results_text.insert(tk.END, f"{i}. {start_marker}{s}\n")
                
                self.last_optimized_route = bestfirst_route
            
            self.results_text.see(tk.END)
            self.status_var.set(f"✅ Optimization complete! Using {algorithm.replace('_', ' ').title()}")
            
        except Exception as e:
            messagebox.showerror("Error", str(e))
            self.status_var.set("❌ Optimization failed")
    
    def show_map(self):
        if hasattr(self, 'last_optimized_route') and self.last_optimized_route:
            self.visualizer.create_interactive_map(self.last_optimized_route)
        else:
            messagebox.showwarning("Warning", "Optimize a route first!")
    
    def animate_route(self):
        if hasattr(self, 'last_optimized_route') and self.last_optimized_route:
            self.visualizer.animate_route(self.last_optimized_route)
        else:
            messagebox.showwarning("Warning", "Optimize a route first!")

# ============== MAIN ==============
if __name__ == "__main__":
    root = tk.Tk()
    app = DeliveryOptimizerApp(root)
    root.mainloop()