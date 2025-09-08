Advanced Audio Analyzer

An interactive web-based tool for comprehensive analysis of audio signals. This application provides a modern interface to analyze real-time recordings, uploaded audio files, or dynamically simulated complex signals, making it ideal for engineers, hobbyists, and students in acoustics and signal processing.

✨ Features

Dual Analysis Modes:

Real Audio: Analyze audio files (.wav, .mp3) from your device or record directly from your microphone.

Simulated Audio: Dynamically create complex audio signals by adding multiple sinusoidal sources with custom names, frequencies, and amplitudes.

Comprehensive Analysis Report:

Time-History Plot: Visualize the audio waveform over time.

Spectrogram: View the frequency content of the signal as it changes over time.

Frequency Spectrum (FFT): Identify dominant frequencies with a smart peak-labeling system that prevents overlap for better readability.

1/1 Octave Band Analysis: Analyze sound pressure levels across standard octave bands.

Key Acoustic Metrics:

Calculates and displays essential metrics like Leq (Equivalent Level), L10 (Peak Level), and L90 (Background Noise Level).

Interactive Plot Viewer:

Clickable Thumbnails: All plots are displayed as interactive thumbnails in the report.

Full-Screen Modal: Click any thumbnail to open the plot in a full-screen, high-resolution viewer.

Zoom & Pan: Use your mouse wheel to zoom in/out and click-and-drag to pan across the plot for detailed inspection.

High-Resolution Download: Download individual plots as high-quality 300 DPI PNG images.

Modern & Responsive UI:

Built with Tailwind CSS for a sleek, dark-themed, and fully responsive user experience.

Features "glassmorphism" effects for a modern look and feel.

🛠️ Tech Stack

Backend: Python with Flask

Frontend: HTML5, Tailwind CSS, and vanilla JavaScript

Core Libraries:

numpy: For numerical operations and signal generation.

scipy: For core signal processing tasks like FFT.

matplotlib: For generating high-quality plots.

soundfile: For reading various audio file formats.

🚀 Getting Started

Follow these instructions to set up and run the project locally.

Prerequisites

Python 3.7+

pip (Python package installer)

Installation & Setup

Clone the repository:

git clone <your-repository-url>
cd <repository-directory>


Create and activate a virtual environment:

Windows:

python -m venv venv
.\venv\Scripts\activate


macOS / Linux:

python3 -m venv venv
source venv/bin/activate


Install the required dependencies:
Create a file named requirements.txt with the following content:

Flask
numpy
matplotlib
scipy
soundfile


Then, run the installation command:

pip install -r requirements.txt


Run the Flask application:

python app.py


Open your web browser and navigate to http://127.0.0.1:5000. The application should now be running!

📂 Project Structure

.
├── app.py              # The main Flask backend server logic
├── static
│   └── plots/          # Directory where generated plot images are saved
├── templates
│   └── index.html      # The single-page HTML file for the frontend
├── uploads/            # Temporary directory for uploaded audio files
└── README.md           # This file


👤 About the Developer

This tool was developed by Dev Pratap Singh.

GitHub: @DevPS326

LinkedIn: devpratapsingh300

Email: devpratapsingh8902@gmail.com
