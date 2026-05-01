#!/usr/bin/env python3
"""
Generate a beep sound file for the QR scanner.
This script creates a simple WAV file with a beep tone.
"""

import wave
import math
import os
import sys

def generate_beep_wav(filename, frequency=800, duration=0.15, sample_rate=44100):
    """
    Generate a simple WAV beep file.
    
    Args:
        filename: Output WAV file path
        frequency: Frequency of the beep in Hz (default 800)
        duration: Duration of the beep in seconds (default 0.15)
        sample_rate: Sample rate in Hz (default 44100)
    """
    # Number of frames (samples)
    num_samples = int(sample_rate * duration)
    
    # Create WAV file
    with wave.open(filename, 'wb') as wav_file:
        # 1 channel (mono), 2 bytes per sample (16-bit), sample rate
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        
        # Generate sine wave samples
        frames = []
        for i in range(num_samples):
            # Calculate sample value (sine wave)
            sample = math.sin(2 * math.pi * frequency * i / sample_rate)
            
            # Apply fade in/out for smoothness (10ms each)
            fade_samples = int(sample_rate * 0.01)  # 10ms
            if i < fade_samples:
                # Fade in
                sample *= i / fade_samples
            elif i >= num_samples - fade_samples:
                # Fade out
                sample *= (num_samples - i) / fade_samples
            
            # Convert to 16-bit integer
            sample_int = int(sample * 32767 * 0.3)  # 0.3 for volume
            sample_int = max(-32768, min(32767, sample_int))  # Clamp
            
            # Convert to bytes (little-endian, signed 16-bit)
            frame = sample_int.to_bytes(2, byteorder='little', signed=True)
            frames.append(frame)
        
        # Write all frames
        wav_file.writeframes(b''.join(frames))
    
    print(f"✓ Beep sound generated: {filename}")


if __name__ == '__main__':
    # Get the directory of this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Output path
    output_dir = os.path.join(script_dir, 'app', 'static', 'audio')
    os.makedirs(output_dir, exist_ok=True)
    
    output_file = os.path.join(output_dir, 'scan-beep.wav')
    
    # Generate the beep
    generate_beep_wav(output_file)
    
    print(f"Audio file ready at: {output_file}")
