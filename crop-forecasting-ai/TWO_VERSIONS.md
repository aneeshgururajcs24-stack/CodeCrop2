# Two Website Versions Available

This project now contains **two separate versions** of the Indian Crop Forecasting AI platform:

## 🔵 Version 1: Simple Crop Forecasting (Current)
**Location**: Main `templates/` folder and `web_app.py`

**Features:**
- Clean, simple interface focused on core functionality
- 4-card homepage layout
- Standard form-based design
- Blue/purple gradient theme (#667eea to #764ba2)
- Essential crop forecasting and recommendation features
- Indian agricultural context (crops, ₹/quintal pricing, bigha units)

**To Run:**
```bash
python web_app.py
```
**Access:** http://localhost:8000

---

## 🟢 Version 2: Comprehensive Farming Platform (Integrated/Backup)
**Location**: `templates_integrated_backup/` folder and `web_app_integrated.py`

**Features:**
- Modern, comprehensive farming journey platform
- Extensive homepage with multiple sections
- Soil testing analysis sections
- Farm-to-market journey guidance
- Interactive profit calculator
- Green agricultural theme (#2E7D32 to #4CAF50)
- Advanced CSS with variables and modern design patterns
- Sticky header navigation
- Mobile-responsive design

**To Run:**
```bash
# First copy the integrated templates back
cp templates_integrated_backup/* templates/
python web_app_integrated.py
```
**Access:** http://localhost:8000

---

## 🔄 Switching Between Versions

### To Switch to Integrated Version:
```bash
# Backup current simple version
cp templates/*.html templates_simple_backup/

# Copy integrated version to main templates
cp templates_integrated_backup/*.html templates/

# Run integrated version
python web_app_integrated.py
```

### To Switch Back to Simple Version:
```bash
# Copy simple templates back
cp templates_simple_backup/*.html templates/

# Run simple version
python web_app.py
```

---

## 📊 Comparison

| Feature | Simple Version | Integrated Version |
|---------|---------------|-------------------|
| Homepage Design | 4-card layout | Multi-section comprehensive |
| Color Scheme | Blue/Purple | Green Agricultural |
| Navigation | Basic links | Sticky header with nav |
| Profit Calculator | None | Interactive calculator |
| Soil Analysis | None | Dedicated sections |
| Farm Journey | None | Step-by-step guidance |
| Mobile Design | Basic responsive | Advanced responsive |
| Loading Speed | Fast | Moderate |
| Complexity | Low | High |

---

## 🎯 Use Cases

**Choose Simple Version** for:
- Quick deployment
- Focus on core AI functionality
- Minimal resource usage
- Simple user interface needs

**Choose Integrated Version** for:
- Comprehensive farming platform
- Modern, professional appearance
- Advanced user experience
- Complete farming journey guidance

---

## 📁 File Structure

```
crop-forecasting-ai/
├── web_app.py                    # Simple version app
├── web_app_integrated.py         # Integrated version app
├── templates/                    # Current active templates (Simple)
├── templates_integrated_backup/  # Integrated version templates
├── templates_simple_backup/      # Simple version backup (if switched)
└── TWO_VERSIONS.md              # This documentation
```

Both versions maintain the same Indian agricultural data and API functionality - only the user interface and user experience differ.