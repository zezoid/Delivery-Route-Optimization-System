import heapq
import random
import time
import math
import json
import os
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional
import networkx as nx
import folium
import webbrowser

# Try to import geopy for address geocoding (optional)
try:
    from geopy.geocoders import Nominatim
    GEOPY_AVAILABLE = True
except ImportError:
    GEOPY_AVAILABLE = False
    print("⚠️ geopy not installed. Address geocoding disabled. Install with: pip install geopy")

# ============== DATA MODELS ==============
@dataclass
class Location:
    """Represents a delivery location"""
    name: str
    lat: float
    lon: float
    address: str = ""
    delivery_time: int = 5
    priority: int = 1
    notes: str = ""
    is_default: bool = False
    is_starting_point: bool = False

class DeliveryRoute:
    def __init__(self, nodes: List[str]):
        self.nodes = nodes
        self.total_distance = 0
        self.total_time = 0
        self.total_cost = 0
        
    def calculate_metrics(self, graph):
        self.total_distance = 0
        self.total_time = 0
        self.total_cost = 0
        
        for i in range(len(self.nodes) - 1):
            distance = graph.get_distance(self.nodes[i], self.nodes[i + 1])
            self.total_distance += distance
            self.total_time += distance * 2
            self.total_cost += distance * 15
        
        for node in self.nodes[1:]:
            loc = graph.get_location(node)
            if loc:
                self.total_time += loc.delivery_time
                if loc.priority == 2:
                    self.total_cost += 50
                elif loc.priority == 3:
                    self.total_cost += 100

# ============== DELIVERY GRAPH ==============
class DeliveryGraph:
    def __init__(self):
        self.locations: Dict[str, Location] = {}
        self.distances: Dict[str, Dict[str, float]] = {}
        self.starting_point: Optional[str] = None
        self.load_default_locations()
        self.load_saved_locations()
        
    def load_default_locations(self):
        default_locs = {
            'HQ': Location('HQ', 28.6139, 77.2090, "Headquarters - Connaught Place, Delhi", 5, 1, True, True),
            'North': Location('North', 28.6500, 77.2300, "North Delhi Hub", 5, 1, True, False),
            'South': Location('South', 28.5500, 77.2000, "South Delhi Hub", 5, 1, True, False),
            'East': Location('East', 28.6000, 77.3000, "East Delhi Hub", 5, 1, True, False),
            'West': Location('West', 28.7000, 77.1000, "West Delhi Hub", 5, 1, True, False),
            'Central': Location('Central', 28.6300, 77.2500, "Central Delhi Hub", 5, 1, True, False)
        }
        
        for key, loc in default_locs.items():
            self.locations[key] = loc
            if loc.is_starting_point:
                self.starting_point = key
        self.calculate_all_distances()
        
    def load_saved_locations(self):
        try:
            with open('custom_locations.json', 'r') as f:
                data = json.load(f)
                for name, loc_data in data.items():
                    loc = Location(
                        name=loc_data['name'],
                        lat=loc_data['lat'],
                        lon=loc_data['lon'],
                        address=loc_data.get('address', ''),
                        delivery_time=loc_data.get('delivery_time', 5),
                        priority=loc_data.get('priority', 1),
                        notes=loc_data.get('notes', ''),
                        is_default=loc_data.get('is_default', False),
                        is_starting_point=loc_data.get('is_starting_point', False)
                    )
                    self.locations[name] = loc
                    if loc.is_starting_point:
                        self.starting_point = name
                print(f"✅ Loaded {len(data)} custom locations")
                self.calculate_all_distances()
        except FileNotFoundError:
            print("📝 No custom locations found")
        except Exception as e:
            print(f"⚠️ Error loading locations: {e}")
    
    def save_locations(self):
        all_locs = {}
        for name, loc in self.locations.items():
            all_locs[name] = {
                'name': loc.name,
                'lat': loc.lat,
                'lon': loc.lon,
                'address': loc.address,
                'delivery_time': loc.delivery_time,
                'priority': loc.priority,
                'notes': loc.notes,
                'is_default': loc.is_default,
                'is_starting_point': loc.is_starting_point
            }
        
        try:
            with open('custom_locations.json', 'w') as f:
                json.dump(all_locs, f, indent=2)
            print(f"💾 Saved {len(all_locs)} locations")
        except Exception as e:
            print(f"⚠️ Error saving locations: {e}")
    
    def calculate_all_distances(self):
        self.distances = {}
        for name1, loc1 in self.locations.items():
            self.distances[name1] = {}
            for name2, loc2 in self.locations.items():
                if name1 != name2:
                    distance = self.haversine_distance(loc1.lat, loc1.lon, loc2.lat, loc2.lon)
                    self.distances[name1][name2] = distance
                else:
                    self.distances[name1][name2] = 0
    
    def haversine_distance(self, lat1, lon1, lat2, lon2):
        R = 6371
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)
        
        a = math.sin(delta_lat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        return round(R * c, 2)
    
    def add_location(self, location: Location):
        if location.name in self.locations:
            return False, "Location name already exists!"
        
        self.locations[location.name] = location
        self.calculate_all_distances()
        self.save_locations()
        return True, f"✅ Location '{location.name}' added successfully!"
    
    def remove_location(self, name: str):
        if name in self.locations:
            if self.starting_point == name:
                self.starting_point = None
            del self.locations[name]
            self.calculate_all_distances()
            self.save_locations()
            return True, f"🗑️ Location '{name}' removed!"
        return False, "Location not found!"
    
    def set_starting_point(self, name: str):
        if name not in self.locations:
            return False, "Location not found!"
        
        for loc in self.locations.values():
            loc.is_starting_point = False
        
        self.locations[name].is_starting_point = True
        self.starting_point = name
        self.save_locations()
        return True, f"📍 '{name}' set as starting point!"
    
    def reset_to_defaults(self):
        self.locations = {}
        self.load_default_locations()
        self.calculate_all_distances()
        self.save_locations()
        return True, "🔄 Reset to default locations!"
    
    def get_starting_point(self) -> Optional[str]:
        return self.starting_point
    
    def get_distance(self, node1: str, node2: str) -> float:
        if node1 in self.distances and node2 in self.distances[node1]:
            return self.distances[node1][node2]
        return float('inf')
    
    def get_all_nodes(self) -> List[str]:
        return list(self.locations.keys())
    
    def get_location(self, name: str) -> Optional[Location]:
        return self.locations.get(name)
    
    def get_neighbors(self, node: str) -> Dict[str, float]:
        return self.distances.get(node, {})
    
    def get_statistics(self):
        total = len(self.get_all_nodes())
        default_count = sum(1 for loc in self.locations.values() if loc.is_default)
        custom = total - default_count
        priorities = {'Normal': 0, 'High': 0, 'Urgent': 0}
        total_time = 0
        for loc in self.locations.values():
            priorities[['Normal', 'High', 'Urgent'][loc.priority-1]] += 1
            total_time += loc.delivery_time
        start_point = self.get_starting_point() or "None"
        
        return {
            'total': total,
            'default': default_count,
            'custom': custom,
            'starting_point': start_point,
            'priorities': priorities,
            'avg_time': total_time/total if total > 0 else 0
        }

# ============== OPTIMIZER ==============
class RouteOptimizer:
    def __init__(self, graph: DeliveryGraph):
        self.graph = graph
        
    def a_star_search(self, start: str, goal: str) -> Tuple[List[str], float, float]:
        start_time = time.time()
        
        def heuristic(node1, node2):
            return self.graph.get_distance(node1, node2)
        
        pq = [(0, start, [start])]
        g_scores = {start: 0}
        visited = set()
        
        while pq:
            f_score, current, path = heapq.heappop(pq)
            
            if current in visited:
                continue
                
            if current == goal:
                return path, g_scores[goal], time.time() - start_time
            
            visited.add(current)
            
            for neighbor, distance in self.graph.get_neighbors(current).items():
                tentative_g = g_scores[current] + distance
                
                if neighbor not in g_scores or tentative_g < g_scores[neighbor]:
                    g_scores[neighbor] = tentative_g
                    h_score = heuristic(neighbor, goal)
                    heapq.heappush(pq, (tentative_g + h_score, neighbor, path + [neighbor]))
        
        return [], float('inf'), time.time() - start_time
    
    def best_first_search(self, start: str, goal: str) -> Tuple[List[str], float, float]:
        start_time = time.time()
        
        def heuristic(node1, node2):
            return self.graph.get_distance(node1, node2)
        
        pq = [(heuristic(start, goal), start, [start], 0)]
        visited = set()
        
        while pq:
            h_value, current, path, current_cost = heapq.heappop(pq)
            
            if current in visited:
                continue
                
            if current == goal:
                return path, current_cost, time.time() - start_time
            
            visited.add(current)
            
            for neighbor, distance in self.graph.get_neighbors(current).items():
                if neighbor not in visited:
                    new_cost = current_cost + distance
                    heapq.heappush(pq, (heuristic(neighbor, goal), neighbor, path + [neighbor], new_cost))
        
        return [], float('inf'), time.time() - start_time
    
    def greedy_multi_stop(self, locations: List[str]) -> Tuple[List[str], float]:
        if len(locations) <= 1:
            return locations, 0
        
        optimized = [locations[0]]
        remaining = locations[1:].copy()
        current = locations[0]
        total_distance = 0
        
        while remaining:
            next_loc = min(remaining, key=lambda x: self.graph.get_distance(current, x))
            optimized.append(next_loc)
            total_distance += self.graph.get_distance(current, next_loc)
            remaining.remove(next_loc)
            current = next_loc
        
        return optimized, total_distance
    
    def a_star_multi_stop(self, locations: List[str]) -> Tuple[List[str], float]:
        if len(locations) <= 1:
            return locations, 0
        
        optimized = [locations[0]]
        total_distance = 0
        
        for i in range(len(locations) - 1):
            path, distance, _ = self.a_star_search(locations[i], locations[i + 1])
            if len(path) > 1:
                optimized.extend(path[1:])
                total_distance += distance
            else:
                optimized.append(locations[i + 1])
                total_distance += self.graph.get_distance(locations[i], locations[i + 1])
        
        return optimized, total_distance

# ============== VISUALIZATION MANAGER ==============
class VisualizationManager:
    def __init__(self, graph: DeliveryGraph):
        self.graph = graph
        
    def animate_route(self, route: List[str]):
        if len(route) < 2:
            return
        import matplotlib.pyplot as plt
        G = nx.Graph()
        for i, node1 in enumerate(route):
            for node2 in route[i+1:]:
                dist = self.graph.get_distance(node1, node2)
                if dist < 20:
                    G.add_edge(node1, node2, weight=dist)
        pos = nx.spring_layout(G, k=2, iterations=50)
        plt.figure(figsize=(14, 10))
        plt.ion()
        for step in range(1, len(route)):
            plt.clf()
            nx.draw(G, pos, with_labels=True, node_color='lightblue', node_size=800, font_size=14, font_weight='bold')
            edges_so_far = [(route[i-1], route[i]) for i in range(1, step+1)]
            nx.draw_networkx_edges(G, pos, edgelist=edges_so_far, edge_color='red', width=4)
            nx.draw_networkx_nodes(G, pos, nodelist=[route[step-1]], node_color='green', node_size=900)
            nx.draw_networkx_nodes(G, pos, nodelist=[route[step]], node_color='yellow', node_size=900)
            dist = self.graph.get_distance(route[step-1], route[step])
            plt.title(f"Step {step}: {route[step-1]} → {route[step]} ({dist} km)", fontsize=16, fontweight='bold')
            plt.pause(1)
        plt.clf()
        nx.draw(G, pos, with_labels=True, node_color='lightblue', node_size=800, font_size=14)
        nx.draw_networkx_edges(G, pos, edgelist=[(route[i], route[i+1]) for i in range(len(route)-1)], 
                              edge_color='green', width=4, style='dashed')
        nx.draw_networkx_nodes(G, pos, nodelist=route, node_color='gold', node_size=900)
        total_dist = sum(self.graph.get_distance(route[i], route[i+1]) for i in range(len(route)-1))
        plt.title(f"Final Optimized Route - Total: {total_dist:.1f} km", fontsize=16, fontweight='bold')
        plt.show(block=True)
        plt.ioff()
    
    def create_interactive_map(self, route: List[str]):
        if not route:
            return
        first_loc = self.graph.get_location(route[0])
        if not first_loc:
            return
        m = folium.Map(location=[first_loc.lat, first_loc.lon], zoom_start=11)
        for i, node in enumerate(route):
            loc = self.graph.get_location(node)
            if not loc:
                continue
            if i == 0:
                icon_color = 'green'
                icon = 'play'
                popup = f"<b>START: {node}</b><br>{loc.address}"
            elif i == len(route) - 1:
                icon_color = 'red'
                icon = 'flag'
                popup = f"<b>END: {node}</b><br>{loc.address}"
            else:
                colors = {1: 'blue', 2: 'orange', 3: 'red'}
                icon_color = colors.get(loc.priority, 'blue')
                icon = 'info-sign'
                priority_text = {1: 'Normal', 2: 'High', 3: 'Urgent'}.get(loc.priority, 'Normal')
                popup = f"<b>{node}</b><br>{loc.address}<br>⏱️ {loc.delivery_time} min<br>⭐ {priority_text}"
            folium.Marker([loc.lat, loc.lon], popup=popup, tooltip=f"Stop {i+1}: {node}",
                         icon=folium.Icon(color=icon_color, icon=icon, prefix='fa')).add_to(m)
        route_coords = [[self.graph.get_location(node).lat, self.graph.get_location(node).lon] 
                       for node in route if self.graph.get_location(node)]
        if len(route_coords) > 1:
            folium.PolyLine(route_coords, color="blue", weight=3, opacity=0.8).add_to(m)
        map_file = f"route_map_{int(time.time())}.html"
        m.save(map_file)
        webbrowser.open(f'file://{os.path.abspath(map_file)}')

# ============== RANDOM ADDRESS GENERATOR ==============
class RandomAddressGenerator:
    AREAS = [
        "Connaught Place", "Chandni Chowk", "Karol Bagh", "Lajpat Nagar", 
        "South Extension", "Greater Kailash", "Hauz Khas", "Green Park",
        "Vasant Kunj", "Dwarka", "Rohini", "Pitampura", "Model Town",
        "Rajouri Garden", "Janakpuri", "Nehru Place", "Okhla", "Noida", "Gurgaon"
    ]
    
    @staticmethod
    def generate_random_coordinates():
        lat = random.uniform(28.4, 28.7)
        lon = random.uniform(77.0, 77.3)
        return round(lat, 6), round(lon, 6)
    
    @staticmethod
    def generate_random_priority():
        rand = random.random()
        if rand < 0.6:
            return 1
        elif rand < 0.9:
            return 2
        else:
            return 3
    
    @staticmethod
    def generate_random_delivery_time():
        return random.randint(3, 20)
    
    @staticmethod
    def generate_random_address():
        area = random.choice(RandomAddressGenerator.AREAS)
        number = random.randint(1, 500)
        return f"House {number}, {area}, New Delhi"

# ============== GEOCODING HELPER ==============
class GeocodingHelper:
    def __init__(self):
        if GEOPY_AVAILABLE:
            try:
                self.geolocator = Nominatim(user_agent="delivery_optimizer")
            except:
                self.geolocator = None
        else:
            self.geolocator = None
    
    def address_to_coords(self, address: str):
        if not self.geolocator:
            return None, None, "Geocoding not available"
        try:
            location = self.geolocator.geocode(address, timeout=10)
            if location:
                return location.latitude, location.longitude, location.address
            return None, None, "Address not found!"
        except Exception as e:
            return None, None, f"Error: {str(e)}"