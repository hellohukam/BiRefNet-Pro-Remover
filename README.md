# 🔮 BiRefNet Pro AI — Background Remover

> **High-Fidelity AI Background Removal Desktop Application for Windows**  
> Powered by **BiRefNet (Bilateral Reference Network)** ONNX engine with **DirectML GPU Acceleration**, multi-worker batch queuing, and crash-resilient resume support.

[![Platform](https://img.shields.io/badge/platform-Windows%20x64-blue.svg)](https://github.com)
[![Engine](https://img.shields.io/badge/Engine-BiRefNet%20ONNX-purple.svg)](https://github.com)
[![Acceleration](https://img.shields.io/badge/Acceleration-DirectML%20%7C%20CPU-success.svg)](https://github.com)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

---

## 🌟 Key Features

- **🎯 Sub-Pixel Edge Precision**: Powered by the state-of-the-art **BiRefNet** neural architecture, capturing intricate hair strands, fur, glass transparency, and complex silhouettes without jagged edges.
- **⚡ DirectML Hardware Acceleration**: Native Windows DirectML execution provider harnesses NVIDIA RTX/GTX, AMD Radeon, and Intel Arc/Iris GPUs out of the box with automatic CPU fallback.
- **📁 Multi-Format Batch Processing**: Batch remove backgrounds from `.jpg`, `.jpeg`, `.png`, `.webp`, `.bmp`, and `.tiff` files.
- **🧵 Multi-Threaded Worker Queue**: Configurable concurrent image processing workers for maximum CPU/GPU utilization.
- **♻️ Crash Recovery & Resume**: Intelligent fingerprint caching tracks completed images so you can stop and resume anytime without re-processing.
- **📦 Offline Model Support**: Supports local offline loading from `/models` or automatic download on first launch.

---

## 🖥️ System Requirements

| Component | Minimum | Recommended |
| :--- | :--- | :--- |
| **Operating System** | Windows 10 (64-bit) | Windows 11 (64-bit) |
| **GPU Acceleration** | DirectX 12 compatible GPU (DirectML) | NVIDIA GeForce RTX or AMD Radeon RX |
| **CPU Fallback** | Multi-core Intel Core i5 / AMD Ryzen 5 | Intel Core i7/i9 or AMD Ryzen 7/9 |
| **RAM** | 8 GB | 16 GB - 32 GB (for parallel workers) |
| **Disk Space** | 1.5 GB free space (for ONNX model) | SSD Storage |

---

## 🚀 Step-by-Step "How to Use" Guide

### 1. Download & Installation

1. Navigate to the [Releases](https://github.com/hellohukam/BiRefNet-Pro-Remover/releases) page.
2. Download `BiRefNetProRemover.exe`.
3. *(Optional for Offline Use)* Download `birefnet-general.onnx` from the release assets and place it into a `models/` directory next to `BiRefNetProRemover.exe`.
4. Double-click `BiRefNetProRemover.exe` to launch.

```text
Recommended Directory Layout:
📂 BiRefNet-Pro-Folder/
├── 📄 BiRefNetProRemover.exe
└── 📂 models/
    └── 🧠 birefnet-general.onnx (972 MB)
```

---

### 2. Operating the Application

```
+-----------------------------------------------------------------------+
|  🔮 BiRefNet Pro AI Background Remover                                |
+-----------------------------------------------------------------------+
|  1. Input Image Selection:                                            |
|     [ 📁 Select Folder ]   [ 🖼️ Select Files ]                         |
|     Selected: C:/Users/Pictures/Product_Photos (45 images)            |
+-----------------------------------------------------------------------+
|  2. Hardware Acceleration:                                            |
|     (•) 🎮 DirectML GPU Acceleration (Fast)   ( ) 🧠 CPU Mode         |
+-----------------------------------------------------------------------+
|  3. Concurrency & Performance:                                        |
|     Concurrent Workers: [ 1 ]  (Use 1 for GPU; 2-4 for multi-core CPU)|
+-----------------------------------------------------------------------+
|  4. Crash Recovery & Cache:                                           |
|     [X] ♻️ Resume Mode — Skip already processed images                |
+-----------------------------------------------------------------------+
|  [             ✨ START BIREFNET BACKGROUND REMOVAL ✨                ] |
+-----------------------------------------------------------------------+
```

#### Step 1: Select Images
- Click **📁 Select Folder** to batch process an entire directory of photos, or **🖼️ Select Files** to pick specific images.

#### Step 2: Choose Hardware Mode
- **DirectML GPU**: Recommended for systems with dedicated graphics cards.
- **CPU Mode**: Best for systems with high-RAM multi-core CPUs without dedicated GPUs.

#### Step 3: Configure Parallel Workers
- Set to `1` when using GPU mode to avoid VRAM contention.
- Set to `2`–`4` in CPU mode if you have 16 GB+ RAM.

#### Step 4: Run
- Click **✨ START BIREFNET BACKGROUND REMOVAL ✨**.
- Processed images will be exported as transparent PNGs inside `Output_BiRefNet_HQ` in the source folder.

---

## 🛠️ Developer Setup & Building from Source

### Prerequisites
- Python 3.10 - 3.13
- Required packages:
```powershell
pip install -r requirements.txt
```

### Running from Source
```powershell
python src/main.py
```

### Compiling Standalone Executable (.exe)
```powershell
pyinstaller BiRefNetProRemover.spec --clean --noconfirm
```
The optimized executable will be built in `dist/BiRefNetProRemover.exe`.

---

## 📜 License

This project is licensed under the MIT License.
