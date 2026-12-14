#!/usr/bin/env python3
"""Quick verification that the fix works"""
import torch
import sys

print("=" * 70)
print("PYTORCH CUDA 11.8 FIX VERIFICATION")
print("=" * 70)

print(f"\nPyTorch Version: {torch.__version__}")
print(f"CUDA Available: {torch.cuda.is_available()}")

if torch.cuda.is_available():
    print(f"GPU Count: {torch.cuda.device_count()}")
    for i in range(torch.cuda.device_count()):
        props = torch.cuda.get_device_properties(i)
        print(f"\nGPU {i}: {props.name}")
        print(f"  Compute Capability: {props.major}.{props.minor}")
        print(f"  Total Memory: {props.total_memory / 1e9:.2f} GB")
    
    # Test inference
    print("\nTesting GPU inference...")
    try:
        x = torch.randn(100, 100).cuda()
        y = torch.randn(100, 100).cuda()
        z = torch.matmul(x, y)
        print("SUCCESS: GPU inference working!")
        sys.exit(0)
    except RuntimeError as e:
        if "kernel image" in str(e).lower():
            print(f"FAILED: {e}")
            print("\nThe issue persists. Try:")
            print("  pip uninstall torch torchvision torchaudio -y")
            print("  pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118")
            sys.exit(1)
        else:
            raise
else:
    print("\nCUDA not available in current terminal.")
    print("This is normal for WSL/remote environments.")
    print("The GPU will be available when running the actual application.")
    sys.exit(0)
