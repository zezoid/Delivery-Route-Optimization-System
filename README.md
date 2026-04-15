# Delivery-Route-Optimization-System
A* &amp; Best-First Search algorithms for delivery route optimization

# 🚚 Smart Delivery Route Optimization System

A route optimization system using A* and Best-First Search algorithms.

---

## ⚡ Quick Setup (Windows & Linux)

### 1️⃣ Install Python

| OS | Command / Method |
|----|------------------|
| **Windows** | Download from [python.org](https://python.org) (Check "Add to PATH") |
| **Linux** | `sudo apt install python3 python3-pip` |

### 2️⃣ Download Project

```bash
git clone https://github.com/yourusername/smart-delivery-optimizer.git
cd smart-delivery-optimizer
```

### 3️⃣ Install Packages

```bash
pip install networkx matplotlib folium
```

### 4️⃣ Run Application

```bash
python delivery_gui.py
```

---

## 📦 Complete Installation Guide

### For Windows 🪟

```batch
# Step 1: Open Command Prompt as Administrator
# Step 2: Install Python (if not installed)
# Download from: https://python.org/downloads/

# Step 3: Install required packages
pip install networkx matplotlib folium geopy

# Step 4: Navigate to project folder
cd C:\Users\YourName\Desktop\smart-delivery-optimizer

# Step 5: Run the application
python delivery_gui.py
```

### For Linux 🐧

```bash
# Step 1: Update system
sudo apt update && sudo apt upgrade -y

# Step 2: Install Python and pip
sudo apt install python3 python3-pip -y

# Step 3: Install required packages
pip3 install networkx matplotlib folium geopy

# Step 4: Navigate to project folder
cd ~/Desktop/smart-delivery-optimizer

# Step 5: Run the application
python3 delivery_gui.py
```

---

## 🚀 Quick Commands Reference

| Task | Windows | Linux |
|------|---------|-------|
| **Install packages** | `pip install networkx matplotlib folium` | `pip3 install networkx matplotlib folium` |
| **Run app** | `python delivery_gui.py` | `python3 delivery_gui.py` |
| **Check Python version** | `python --version` | `python3 --version` |
| **List installed packages** | `pip list` | `pip3 list` |

---

## 🎮 How to Use (3 Simple Steps)

### Step 1: Add Locations
- Click **"SELECT FROM MAP"** or enter coordinates manually

### Step 2: Select Route
- **Check boxes** next to locations
- Click **"Add Selected to Route"**

### Step 3: Optimize
- Choose **A* or Best-First** algorithm
- Click **"OPTIMIZE ROUTE"**
- Click **"Show Interactive Map"**

---

## ❓ Common Issues & Fixes

| Problem | Solution |
|---------|----------|
| `'pip' not recognized` | Reinstall Python and check "Add to PATH" |
| `module not found` | Run `pip install networkx matplotlib folium` |
| **Map not opening** | Check internet connection |
| **Permission denied (Linux)** | Run `sudo pip3 install package-name` |

---

## 📁 Project Files

```
smart-delivery-optimizer/
├── delivery_backend.py    # Backend (don't run)
├── delivery_gui.py        # RUN THIS FILE ✅
└── custom_locations.json  # Auto-created (saves your locations)
```

---

## ✅ Verification Test

Run this to verify everything is working:

```bash
python -c "import tkinter, networkx, matplotlib, folium; print('✅ Ready to run!')"
```

If you see **"✅ Ready to run!"** , you're all set!

---

## 📞 Need Help?

- Ensure Python 3.8+ is installed
- Run commands in the **same folder** as `delivery_gui.py`
- **Internet required** for maps feature

---

**Happy Optimizing! 🚚**
```
