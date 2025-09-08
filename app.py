import os
import uuid
import numpy as np
import matplotlib
matplotlib.use('Agg') # Non-interactive backend for web server
import matplotlib.pyplot as plt
from flask import Flask, render_template, request, jsonify
from scipy.fft import fft, fftfreq
from scipy.signal import find_peaks
import soundfile as sf
import traceback

# --- Flask App Setup ---
app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
PLOTS_FOLDER = os.path.join(BASE_DIR, 'static', 'plots')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['PLOTS_FOLDER'] = PLOTS_FOLDER


# --- Signal Generation Function ---
def generate_mock_noise_signal(sources, noise_amp, duration=5, sampling_rate=44100):
    """Generates a simulated signal from a list of dynamic sources."""
    n_samples = sampling_rate * duration
    t = np.linspace(0, duration, n_samples, endpoint=False)
    total_signal = np.zeros(n_samples)
    for source in sources:
        try:
            freq, amp = float(source.get('freq', 0)), float(source.get('amp', 0))
            total_signal += amp * np.sin(2 * np.pi * freq * t)
        except (ValueError, TypeError):
            continue
    total_signal += noise_amp * np.random.randn(n_samples)
    return total_signal, sampling_rate

# --- Core Analysis & Plotting Functions ---

def calculate_acoustic_metrics(signal, sampling_rate):
    if len(signal) == 0: return {}
    chunk_size = sampling_rate // 10
    num_chunks = len(signal) // chunk_size
    if num_chunks < 1: return {'Leq': 'N/A', 'L10': 'N/A', 'L90': 'N/A'}
    spl_levels = []
    for i in range(num_chunks):
        chunk = signal[i*chunk_size:(i+1)*chunk_size]
        rms_val = np.sqrt(np.mean(chunk**2))
        if rms_val > 1e-10: spl_levels.append(20 * np.log10(rms_val))
    if not spl_levels: return {}
    spl_levels = np.array(spl_levels)[np.isfinite(spl_levels)]
    if len(spl_levels) < 10: return {'Leq': 'N/A', 'L10': 'N/A', 'L90': 'N/A'}
    mean_square_val = np.mean(10**(spl_levels / 10))
    leq = 10 * np.log10(mean_square_val)
    sorted_levels = np.sort(spl_levels)[::-1]
    l10 = sorted_levels[int(len(sorted_levels) * 0.10)]
    l90 = sorted_levels[int(len(sorted_levels) * 0.90)]
    return {'Leq': leq, 'L10': l10, 'L90': l90}

def calculate_octave_bands(freqs, mags):
    center_freqs = np.array([31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000])
    lower_bounds, upper_bounds = center_freqs / np.sqrt(2), center_freqs * np.sqrt(2)
    octave_levels = []
    for i in range(len(center_freqs)):
        band_indices = np.where((freqs >= lower_bounds[i]) & (freqs < upper_bounds[i]))
        band_energy = np.sum(mags[band_indices]**2)
        octave_levels.append(10 * np.log10(band_energy) if band_energy > 0 else -np.inf)
    octave_levels = np.array(octave_levels)
    finite_levels = octave_levels[np.isfinite(octave_levels)]
    if len(finite_levels) > 0: octave_levels -= np.max(finite_levels)
    return center_freqs, octave_levels

def save_individual_plot(plot_func, plot_args, plot_kwargs, filename_suffix):
    """A helper function to create, save, and close a single plot."""
    plt.style.use('seaborn-v0_8-darkgrid')
    fig, ax = plt.subplots(figsize=(10, 6))
    plot_func(ax, *plot_args, **plot_kwargs)
    plot_filename = f"{uuid.uuid4().hex}_{filename_suffix}.png"
    plot_path = os.path.join(app.config['PLOTS_FOLDER'], plot_filename)
    plt.savefig(plot_path, bbox_inches='tight', dpi=300)
    plt.close(fig)
    return plot_filename

def analyze_and_plot(signal, sr):
    """Performs analysis and generates paths for four individual plots."""
    n = len(signal)
    t = np.linspace(0., n / sr, n)
    yf = fft(signal)
    xf = fftfreq(n, 1 / sr)[:n//2]
    magnitude = 2.0/n * np.abs(yf[0:n//2])
    db_magnitude = 20 * np.log10(magnitude + 1e-12)

    peaks_idx, _ = find_peaks(magnitude, height=np.percentile(magnitude, 99.5), distance=50)
    detected_peaks = {'freqs': xf[peaks_idx], 'mags': magnitude[peaks_idx]}
    
    center_freqs, octave_levels = calculate_octave_bands(xf, magnitude)

    # Define plot functions for the helper
    def plot_time(ax, t, signal):
        ax.plot(t, signal, lw=0.7, color='royalblue')
        ax.set_title('Time-History', fontsize=16); ax.set_xlabel('Time (s)'); ax.set_ylabel('Amplitude')
        ax.grid(True, which='both', linestyle='--', linewidth=0.5)

    def plot_spec(ax, signal, sr):
        ax.specgram(signal, Fs=sr, NFFT=1024, cmap='viridis', scale='dB')
        ax.set_title('Spectrogram', fontsize=16); ax.set_xlabel('Time (s)'); ax.set_ylabel('Frequency (Hz)')
        ax.set_ylim(0, sr/2)
        
    def plot_fft_spec(ax, xf, db_magnitude, peaks_idx, sr):
        ax.plot(xf, db_magnitude, color='crimson')
        ax.set_title('Frequency Spectrum (FFT)', fontsize=16); ax.set_xlabel('Frequency (Hz)'); ax.set_ylabel('Magnitude (dB)')
        ax.set_xlim(20, sr/2); ax.set_xscale('log')
        ax.grid(True, which='both', linestyle='--', linewidth=0.5)

        # --- NEW: Smart Annotation Logic ---
        if len(peaks_idx) > 0:
            sorted_peaks = sorted(peaks_idx, key=lambda i: db_magnitude[i], reverse=True)
            annotated_freqs = []
            min_log_dist = 0.1 # Minimum distance on log scale to avoid overlap

            for peak in sorted_peaks:
                freq, mag_db = xf[peak], db_magnitude[peak]
                if not any(abs(np.log10(freq) - np.log10(af)) < min_log_dist for af in annotated_freqs):
                    if len(annotated_freqs) < 5: # Limit to 5 clean annotations
                        ax.annotate(f'{freq:.1f} Hz',
                                    xy=(freq, mag_db),
                                    xytext=(0, 12), textcoords='offset points', # Use offset points for consistent spacing
                                    ha='center', va='bottom',
                                    arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0.1', color='black'),
                                    bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="black", lw=0.5, alpha=0.8))
                        annotated_freqs.append(freq)

    def plot_octave(ax, center_freqs, octave_levels):
        bar_labels = [f'{cf}' if cf < 1000 else f'{cf/1000:.1f}k' for cf in center_freqs]
        colors = plt.cm.plasma(np.linspace(0, 1, len(center_freqs)))
        ax.bar(bar_labels, octave_levels, color=colors, edgecolor='black')
        ax.set_title('1/1 Octave Band SPL', fontsize=16); ax.set_xlabel('Frequency Band (Hz)'); ax.set_ylabel('Relative SPL (dB)')
        ax.tick_params(axis='x', rotation=45)
        ax.grid(True, which='both', linestyle='--', linewidth=0.5, axis='y')

    # Generate and save each plot
    plot_filenames = {
        'time': save_individual_plot(plot_time, (t, signal), {}, 'time_history'),
        'spectrogram': save_individual_plot(plot_spec, (signal, sr), {}, 'spectrogram'),
        'fft': save_individual_plot(plot_fft_spec, (xf, db_magnitude, peaks_idx, sr), {}, 'fft'),
        'octave': save_individual_plot(plot_octave, (center_freqs, octave_levels), {}, 'octave_band')
    }

    return plot_filenames, detected_peaks

# --- Flask Routes ---
@app.route('/')
def index():
    return render_template('index.html')

def process_and_respond(signal, sr):
    """Helper to avoid code duplication in Flask routes."""
    metrics = calculate_acoustic_metrics(signal, sr)
    plot_filenames, peaks = analyze_and_plot(signal, sr)
    
    plot_urls = {key: f'/static/plots/{fname}' for key, fname in plot_filenames.items()}
    
    return jsonify({
        'plot_urls': plot_urls,
        'metrics': {
            'Leq': f"{metrics.get('Leq', 0):.2f} dBFS",
            'L10': f"{metrics.get('L10', 0):.2f} dBFS",
            'L90': f"{metrics.get('L90', 0):.2f} dBFS"
        },
        'peaks': [f"{freq:.1f} Hz" for freq in peaks['freqs'][:5]]
    })

@app.route('/analyze_simulated', methods=['POST'])
def analyze_simulated_route():
    try:
        data = request.get_json()
        sources = data.get('sources', [])
        noise_amp = float(data.get('noise_amp', 0.1))
        signal, sr = generate_mock_noise_signal(sources, noise_amp)
        return process_and_respond(signal, sr)
    except Exception as e:
        print(traceback.format_exc())
        return jsonify({'error': f"Simulation failed: {str(e)}"}), 500

@app.route('/analyze', methods=['POST'])
def analyze_audio_route():
    if 'audio_data' not in request.files:
        return jsonify({'error': 'No audio file found'}), 400
    audio_file = request.files['audio_data']
    temp_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{uuid.uuid4().hex}")
    audio_file.save(temp_path)
    try:
        signal, sr = sf.read(temp_path, dtype='float32')
        if signal.ndim > 1: signal = signal.mean(axis=1)
        return process_and_respond(signal, sr)
    except Exception as e:
        print(traceback.format_exc())
        return jsonify({'error': f"Audio processing failed: {str(e)}"}), 500
    finally:
        if os.path.exists(temp_path): os.remove(temp_path)

if __name__ == '__main__':
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['PLOTS_FOLDER'], exist_ok=True)
    app.run(debug=True)

