"""
GPU & CPU Monitoring Utility

Provides real-time GPU usage statistics from nvidia-smi and CPU stats from psutil.
Used for monitoring both NVIDIA GPU and CPU performance during detection.
"""

import subprocess
import logging
import re
from typing import Optional, Dict, Any
import psutil
import sys

logger = logging.getLogger(__name__)


def get_gpu_usage() -> Optional[Dict[str, Any]]:
    """
    Query nvidia-smi for real-time GPU usage statistics.
    
    Returns:
        Dict with keys: 
            - 'gpu_index': GPU index (0, 1, etc.)
            - 'name': GPU model name
            - 'utilization': GPU utilization percentage
            - 'memory_used': Memory used (MB)
            - 'memory_total': Total memory (MB)
            - 'memory_percent': Memory utilization percentage
            - 'temperature': Temperature in Celsius
        None if nvidia-smi not available or query fails
    """
    try:
        # Query first GPU (index 0)
        cmd = [
            'nvidia-smi',
            '--query-gpu=index,name,utilization.gpu,memory.used,memory.total,temperature.gpu',
            '--format=csv,noheader,nounits',
            '-i', '0'  # Query GPU 0 only
        ]
        
        # Hide command window on Windows
        startupinfo = None
        if sys.platform == 'win32':
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = subprocess.SW_HIDE
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=2,
            startupinfo=startupinfo
        )
        
        if result.returncode != 0:
            logger.debug(f"nvidia-smi failed: {result.stderr}")
            return None
        
        # Parse output: 0, NVIDIA GeForce RTX 3090, 45, 8192, 24576, 65
        output = result.stdout.strip()
        parts = [p.strip() for p in output.split(',')]
        
        if len(parts) < 6:
            logger.debug(f"Unexpected nvidia-smi output format: {output}")
            return None
        
        gpu_index = int(parts[0])
        name = parts[1]
        util_gpu = float(parts[2])
        mem_used = float(parts[3])
        mem_total = float(parts[4])
        temperature = float(parts[5])
        
        mem_percent = (mem_used / mem_total * 100) if mem_total > 0 else 0
        
        return {
            'gpu_index': gpu_index,
            'name': name,
            'utilization': util_gpu,
            'memory_used': mem_used,
            'memory_total': mem_total,
            'memory_percent': mem_percent,
            'temperature': temperature
        }
    
    except FileNotFoundError:
        logger.debug("nvidia-smi not found - GPU not available or NVIDIA drivers not installed")
        return None
    except subprocess.TimeoutExpired:
        logger.warning("nvidia-smi query timed out")
        return None
    except (ValueError, IndexError) as e:
        logger.warning(f"Failed to parse nvidia-smi output: {e}")
        return None
    except Exception as e:
        logger.debug(f"GPU usage query failed: {e}")
        return None


def get_nvidia_driver_version() -> Optional[str]:
    """
    Get NVIDIA driver version using nvidia-smi.
    
    Returns:
        Driver version string (e.g., "552.44") or None if not available
    """
    try:
        cmd = ['nvidia-smi', '--query-gpu=driver_version', '--format=csv,noheader', '-i', '0']
        
        startupinfo = None
        if sys.platform == 'win32':
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = subprocess.SW_HIDE
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=2,
            startupinfo=startupinfo
        )
        
        if result.returncode == 0:
            driver_version = result.stdout.strip()
            return driver_version if driver_version else None
        
        return None
    except (FileNotFoundError, subprocess.TimeoutExpired, Exception) as e:
        logger.debug(f"Could not retrieve driver version: {e}")
        return None


def format_gpu_stats(stats: Optional[Dict[str, Any]]) -> str:
    """
    Format GPU stats for display.
    
    Args:
        stats: Dict returned from get_gpu_usage()
        
    Returns:
        Formatted string for UI display
    """
    if not stats:
        return "GPU: Not Available"
    
    return (
        f"GPU: {stats['name'][:30]} | "
        f"Util: {stats['utilization']:.1f}% | "
        f"Mem: {stats['memory_used']:.0f}/{stats['memory_total']:.0f}MB ({stats['memory_percent']:.1f}%) | "
        f"Temp: {stats['temperature']:.0f}°C"
    )


def format_gpu_compact(stats: Optional[Dict[str, Any]]) -> str:
    """
    Format GPU stats in compact form for status bar.
    
    Args:
        stats: Dict returned from get_gpu_usage()
        
    Returns:
        Compact string (e.g., "45% | 8.2GB")
    """
    if not stats:
        return "GPU: N/A"
    
    mem_gb = stats['memory_used'] / 1024.0
    return f"GPU: {stats['utilization']:.0f}% | {mem_gb:.1f}GB | {stats['temperature']:.0f}°C"


def get_cpu_usage() -> Dict[str, Any]:
    """
    Query system CPU and memory usage statistics using psutil.
    
    Returns:
        Dict with keys:
            - 'cpu_percent': CPU utilization percentage (0-100)
            - 'memory_percent': Memory utilization percentage
            - 'memory_used': Memory used (MB)
            - 'memory_total': Total memory (MB)
            - 'cpu_count': Number of CPU cores
            - 'cpu_freq': CPU frequency in GHz (if available)
    """
    try:
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        cpu_count = psutil.cpu_count()
        cpu_freq = psutil.cpu_freq()
        
        return {
            'cpu_percent': cpu_percent,
            'memory_percent': memory.percent,
            'memory_used': memory.used / (1024 * 1024),  # Convert to MB
            'memory_total': memory.total / (1024 * 1024),  # Convert to MB
            'cpu_count': cpu_count,
            'cpu_freq': cpu_freq.current / 1000 if cpu_freq else 0  # Convert MHz to GHz
        }
    except Exception as e:
        logger.debug(f"Failed to get CPU stats: {e}")
        return {}


def format_cpu_stats(stats: Optional[Dict[str, Any]]) -> str:
    """
    Format CPU stats for display.
    
    Args:
        stats: Dict returned from get_cpu_usage()
        
    Returns:
        Formatted string for UI display
    """
    if not stats:
        return "CPU: Not Available"
    
    mem_gb = stats['memory_used'] / 1024.0
    total_gb = stats['memory_total'] / 1024.0
    freq_str = f" | {stats['cpu_freq']:.1f}GHz" if stats['cpu_freq'] > 0 else ""
    
    return (
        f"CPU: {stats['cpu_percent']:.1f}% | "
        f"Memory: {mem_gb:.1f}/{total_gb:.1f}GB ({stats['memory_percent']:.1f}%){freq_str}"
    )


def format_cpu_compact(stats: Optional[Dict[str, Any]]) -> str:
    """
    Format CPU stats in compact form for status bar.
    
    
    Args:
        stats: Dict returned from get_cpu_usage()
        
    Returns:
        Compact string (e.g., "45% CPU | 8.2GB")
    """
    if not stats:
        return "CPU: N/A"
    
    mem_gb = stats['memory_used'] / 1024.0
    return f"CPU: {stats['cpu_percent']:.0f}% | {mem_gb:.1f}GB"


def check_gpu_compatibility() -> Dict[str, Any]:
    """
    Check NVIDIA GPU compatibility for YOLOv8 detection.
    
    Returns:
        Dict with keys:
            - 'available': bool - GPU detected
            - 'compatible': bool - GPU is compatible
            - 'model': str - GPU model name
            - 'compute_capability': str - CUDA compute capability
            - 'optimization_level': str - Optimization tier (Optimized/Compatible/Partial/Limited)
            - 'memory_gb': float - Total GPU memory in GB
            - 'features': list - Supported features
            - 'warnings': list - Any warnings or limitations
    """
    result = {
        'available': False,
        'compatible': False,
        'model': '',
        'compute_capability': '',
        'optimization_level': 'N/A',
        'memory_gb': 0,
        'features': [],
        'warnings': [],
        'reason': ''
    }
    
    try:
        import torch
        
        if not torch.cuda.is_available():
            result['warnings'].append("CUDA not available - GPU not detected")
            result['reason'] = "CUDA not available - GPU not detected"
            return result

        # Mark GPU present after confirming CUDA available
        result['available'] = True
        
        # Get GPU info
        gpu_name = torch.cuda.get_device_name(0)
        result['model'] = gpu_name
        
        # Get compute capability
        major, minor = torch.cuda.get_device_capability(0)
        result['compute_capability'] = f"{major}.{minor}"
        
        # Get GPU memory
        gpu_memory_mb = torch.cuda.get_device_properties(0).total_memory / (1024 * 1024)
        result['memory_gb'] = gpu_memory_mb / 1024

        # Basic CUDA runtime sanity test using a tiny tensor operation
        try:
            test_tensor = torch.tensor([1.0], device='cuda')
            _ = (test_tensor * 2).cpu().item()
            result['compatible'] = True
            result['features'] = [
                'CUDA runtime available',
                'Simple tensor computation verified'
            ]
        except Exception as e:
            runtime_err = str(e)
            result['warnings'].append(f"CUDA runtime test failed: {runtime_err}")
            result['optimization_level'] = 'Limited'
            result['reason'] = f"CUDA runtime initialization failed: {runtime_err}"
            result['compatible'] = False
            return result

        # Check compatibility based on compute capability only, not explicit model names
        if major >= 12 or (major == 8 and minor >= 6):
            result['optimization_level'] = 'Optimized'
            result['features'].extend([
                'FP32 inference',
                'FP16 inference',
                'TensorRT-friendly architecture'
            ])
        elif major >= 7 and minor >= 5:
            result['optimization_level'] = 'Compatible'
            result['features'].extend([
                'FP32 inference',
                'Real-time inference'
            ])
        elif major >= 6 and minor >= 1:
            result['optimization_level'] = 'Compatible'
            result['features'].extend([
                'FP32 inference',
                'Slower performance on older architecture'
            ])
            result['warnings'].append('Older GPU architecture - expect reduced performance')
        else:
            result['optimization_level'] = 'Limited'
            result['compatible'] = False
            result['warnings'].append(f"Compute capability {result['compute_capability']} may have limited support")
            result['reason'] = f"Compute capability {result['compute_capability']} may have limited support"
        
        # Memory check
        if result['memory_gb'] < 4:
            result['warnings'].append(f"Low GPU memory ({result['memory_gb']:.1f}GB) - may cause issues with large batches")
        elif result['memory_gb'] >= 8:
            result['features'].append('Large batch processing support')
        
        # If no explicit reason was set but there are warnings, expose the last warning as the reason
        if not result.get('reason') and result.get('warnings'):
            result['reason'] = result['warnings'][-1]

        return result
    
    except Exception as e:
        logger.debug(f"Failed to check GPU compatibility: {e}")
        result['warnings'].append(str(e))
        result['reason'] = str(e)
        return result


def check_model_compatibility(model_path: str, gpu_available: bool = False) -> Dict[str, Any]:
    """
    Check YOLOv8 model compatibility with detected hardware.
    
    Performs FUNCTIONAL compatibility test by attempting inference.
    If model cannot perform inference on the detected device, it's marked incompatible.
    
    Args:
        model_path: Path to the model file (e.g., 'my_model.pt')
        gpu_available: Whether GPU is available
        
    Returns:
        Dict with keys:
            - 'model_exists': bool - Model file found
            - 'model_format': str - Format (PT, ONNX, TensorRT, etc.)
            - 'model_size_mb': float - Model file size in MB
            - 'compatible': bool - Model RUNS successfully on hardware (functional test)
            - 'optimization_possible': bool - Can be optimized
            - 'recommended_format': str - Recommended format for this GPU
            - 'features': list - Supported inference modes
            - 'warnings': list - Any compatibility warnings
    """
    result = {
        'model_exists': False,
        'model_format': 'Unknown',
        'model_size_mb': 0,
        'compatible': False,
        'optimization_possible': False,
        'recommended_format': 'CPU',
        'running_on': 'CPU',
        'features': [],
        'warnings': [],
        'reason': ''
    }
    
    try:
        import os
        
        # Check if model exists
        if not os.path.exists(model_path):
            msg = f"Model file not found: {model_path}"
            result['warnings'].append(msg)
            result['reason'] = msg
            return result
        
        result['model_exists'] = True
        model_size_mb = os.path.getsize(model_path) / (1024 * 1024)
        result['model_size_mb'] = model_size_mb
        
        # Detect model format
        lowered = model_path.lower()
        if lowered.endswith(('.pth', '.pkl')):
            result['model_format'] = 'Unsupported legacy checkpoint'
            result['features'].append('Ultralytics YOLO .pt or ONNX required')
            result['compatible'] = False
            result['reason'] = 'Legacy checkpoint formats are not supported'
            result['warnings'].append('Use a native Ultralytics YOLO checkpoint with a .pt extension')
            return result

        if lowered.endswith('.pt'):
            result['model_format'] = 'PyTorch (.pt)'
            result['features'].append('PyTorch inference')
            
            if gpu_available:
                result['optimization_possible'] = True
                result['recommended_format'] = 'TensorRT'
                result['features'].extend([
                    'CUDA acceleration',
                    'FP32 inference',
                    'FP16 inference (GPU)',
                    'Dynamic shape'
                ])
                # FUNCTIONAL TEST: Try loading model on GPU
                try:
                    from ultralytics import YOLO
                    logger.debug(f"Testing model inference on GPU: {model_path}")
                    test_model = YOLO(model_path)
                    test_model.to('cuda')
                    # Quick inference test on small dummy image
                    import numpy as np
                    dummy_img = np.zeros((640, 640, 3), dtype=np.uint8)
                    _ = test_model.predict(dummy_img, verbose=False, conf=0.5)
                    result['compatible'] = True
                    result['running_on'] = 'GPU'
                    logger.debug("✅ GPU inference test PASSED")
                except Exception as e:
                    err_text = str(e)
                    result['warnings'].append(f"GPU inference failed: {err_text}")
                    logger.warning(f"❌ GPU inference test FAILED: {e}")
                    if "out of memory" in err_text.lower():
                        result['reason'] = "GPU inference failed due to out of memory. Trying CPU fallback."
                        try:
                            from ultralytics import YOLO
                            logger.debug(f"Testing model inference on CPU after GPU OOM: {model_path}")
                            cpu_model = YOLO(model_path)
                            cpu_model.to('cpu')
                            _ = cpu_model.predict(dummy_img, verbose=False, conf=0.5)
                            result['compatible'] = True
                            result['running_on'] = 'CPU'
                            result['recommended_format'] = 'PyTorch (CPU fallback)'
                            result['features'].append('CPU fallback inference')
                            result['warnings'].append("GPU OOM recovered: model runs on CPU.")
                            logger.debug("✅ CPU fallback inference test PASSED")
                        except Exception as cpu_e:
                            result['compatible'] = False
                            result['reason'] = f"GPU OOM fallback failed: {cpu_e}"
                            result['warnings'].append(f"CPU fallback failed: {cpu_e}")
                            logger.warning(f"❌ CPU fallback test FAILED: {cpu_e}")
                    else:
                        result['compatible'] = False
                        result['reason'] = err_text
            else:
                result['recommended_format'] = 'PyTorch (CPU)'
                result['features'].append('CPU inference')
                if model_size_mb > 200:
                    result['warnings'].append("Large model for CPU - expect slow inference")
                # FUNCTIONAL TEST: Try loading model on CPU
                try:
                    from ultralytics import YOLO
                    logger.debug(f"Testing model inference on CPU: {model_path}")
                    test_model = YOLO(model_path)
                    test_model.to('cpu')
                    # Quick inference test on small dummy image
                    import numpy as np
                    dummy_img = np.zeros((640, 640, 3), dtype=np.uint8)
                    _ = test_model.predict(dummy_img, verbose=False, conf=0.5)
                    result['compatible'] = True
                    logger.debug("✅ CPU inference test PASSED")
                except Exception as e:
                    result['compatible'] = False
                    result['warnings'].append(f"CPU inference failed: {str(e)}")
                    logger.warning(f"❌ CPU inference test FAILED: {e}")
        
        elif lowered.endswith('.onnx'):
            result['model_format'] = 'ONNX (.onnx)'
            result['features'].append('ONNX Runtime inference')
            
            if gpu_available:
                result['optimization_possible'] = True
                result['recommended_format'] = 'ONNX + TensorRT'
                result['features'].extend([
                    'CUDA acceleration',
                    'Cross-platform',
                    'Optimized inference'
                ])
                # FUNCTIONAL TEST
                try:
                    from ultralytics import YOLO
                    logger.debug(f"Testing ONNX model on GPU: {model_path}")
                    test_model = YOLO(model_path)
                    test_model.to('cuda')
                    import numpy as np
                    dummy_img = np.zeros((640, 640, 3), dtype=np.uint8)
                    _ = test_model.predict(dummy_img, verbose=False, conf=0.5)
                    result['compatible'] = True
                except Exception as e:
                    result['compatible'] = False
                    result['warnings'].append(f"ONNX GPU inference failed: {str(e)}")
                    logger.warning(f"❌ ONNX GPU inference test FAILED: {e}")
            else:
                result['recommended_format'] = 'ONNX (CPU)'
                result['features'].append('CPU inference')
                try:
                    from ultralytics import YOLO
                    logger.debug(f"Testing ONNX model on CPU: {model_path}")
                    test_model = YOLO(model_path)
                    import numpy as np
                    dummy_img = np.zeros((640, 640, 3), dtype=np.uint8)
                    _ = test_model.predict(dummy_img, verbose=False, conf=0.5)
                    result['compatible'] = True
                except Exception as e:
                    result['compatible'] = False
                    result['warnings'].append(f"ONNX CPU inference failed: {str(e)}")
        
        elif model_path.endswith('.engine'):
            result['model_format'] = 'TensorRT (.engine)'
            result['features'].append('TensorRT inference')
            
            if gpu_available:
                result['optimization_possible'] = False  # Already optimized
                result['recommended_format'] = 'TensorRT (Ready)'
                result['features'].extend([
                    'Maximum GPU optimization',
                    'Fastest inference',
                    'FP32 & FP16'
                ])
                # FUNCTIONAL TEST
                try:
                    from ultralytics import YOLO
                    logger.debug(f"Testing TensorRT model on GPU: {model_path}")
                    test_model = YOLO(model_path)
                    import numpy as np
                    dummy_img = np.zeros((640, 640, 3), dtype=np.uint8)
                    _ = test_model.predict(dummy_img, verbose=False, conf=0.5)
                    result['compatible'] = True
                except Exception as e:
                    result['compatible'] = False
                    result['warnings'].append(f"TensorRT inference failed: {str(e)}")
                    logger.warning(f"❌ TensorRT inference test FAILED: {e}")
            else:
                result['compatible'] = False
                result['warnings'].append("TensorRT model requires GPU - CPU inference not supported")
        
        elif model_path.endswith('.xml') or model_path.endswith('.bin'):
            result['model_format'] = 'OpenVINO'
            result['features'].append('OpenVINO inference')
            if gpu_available:
                result['optimization_possible'] = True
                result['recommended_format'] = 'OpenVINO (GPU)'
                result['features'].append('GPU acceleration')
                try:
                    from ultralytics import YOLO
                    logger.debug(f"Testing OpenVINO model on GPU: {model_path}")
                    test_model = YOLO(model_path)
                    test_model.to('cuda')
                    import numpy as np
                    dummy_img = np.zeros((640, 640, 3), dtype=np.uint8)
                    _ = test_model.predict(dummy_img, verbose=False, conf=0.5)
                    result['compatible'] = True
                except Exception as e:
                    result['compatible'] = False
                    result['warnings'].append(f"OpenVINO GPU inference failed: {str(e)}")
            else:
                result['recommended_format'] = 'OpenVINO (CPU)'
                try:
                    from ultralytics import YOLO
                    logger.debug(f"Testing OpenVINO model on CPU: {model_path}")
                    test_model = YOLO(model_path)
                    import numpy as np
                    dummy_img = np.zeros((640, 640, 3), dtype=np.uint8)
                    _ = test_model.predict(dummy_img, verbose=False, conf=0.5)
                    result['compatible'] = True
                except Exception as e:
                    result['compatible'] = False
                    result['warnings'].append(f"OpenVINO CPU inference failed: {str(e)}")
        
        else:
            result['model_format'] = 'Unknown format'
            result['warnings'].append(f"Unknown model format: {model_path}")
        
        # Size-based recommendations
        if model_size_mb < 50:
            result['features'].append('Lightweight model')
        elif model_size_mb > 200:
            result['warnings'].append(f"Large model ({model_size_mb:.0f}MB) - requires 8GB+ GPU memory")
            if not gpu_available:
                result['warnings'].append("Large model + CPU only = very slow inference")
        
        if not result['reason'] and result['warnings']:
            result['reason'] = result['warnings'][-1]

        return result

    except Exception as e:
        logger.debug(f"Failed to check model compatibility: {e}")
        result['warnings'].append(str(e))
        result['reason'] = str(e)
        return result


def get_system_cuda_version() -> str:
    """
    Query system CUDA runtime version from nvidia-smi.
    
    Returns:
        CUDA version string (e.g., "13.1" or "12.4") or error message
    """
    try:
        cmd = ['nvidia-smi', '--query-gpu=driver_version', '--format=csv,noheader']
        
        startupinfo = None
        if sys.platform == 'win32':
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = subprocess.SW_HIDE
        
        result = subprocess.run(cmd, capture_output=True, text=True, startupinfo=startupinfo, timeout=5)
        
        if result.returncode == 0 and result.stdout.strip():
            # Output might be like "591.74"
            # We need to infer CUDA version from driver version
            # Try to get it another way - nvidia-smi shows CUDA version in header
            cmd2 = ['nvidia-smi', '--query', '--display=INDEX,GPU_NAME,DRIVER_VERSION,VBIOS_VERSION']
            result2 = subprocess.run(cmd2, capture_output=True, text=True, startupinfo=startupinfo, timeout=5)
            
            if result2.returncode == 0:
                output = result2.stdout
                # Look for CUDA version in output
                cuda_match = re.search(r'CUDA\s+Version:\s+(\d+\.\d+)', output)
                if cuda_match:
                    return cuda_match.group(1)
                
                # Fallback: parse driver version to estimate CUDA version
                # Driver 591+ typically supports CUDA 13.1
                driver_match = re.search(r'(\d+)\.', result.stdout)
                if driver_match:
                    driver_major = int(driver_match.group(1))
                    if driver_major >= 590:
                        return "13.1+ (estimated from driver)"
                    elif driver_major >= 520:
                        return "12.x (estimated from driver)"
            
            return "Unknown"
        else:
            return "CUDA info unavailable"
    except subprocess.TimeoutExpired:
        return "nvidia-smi timeout"
    except FileNotFoundError:
        return "nvidia-smi not found"
    except Exception as e:
        logger.debug(f"Error getting CUDA version: {e}")
        return f"Error: {str(e)[:30]}"


def check_full_compatibility(model_path: str) -> Dict[str, Any]:
    """
    Check complete system compatibility (GPU + Model).
    
    Args:
        model_path: Path to the model file
        
    Returns:
        Dict with both GPU and model compatibility info
    """
    import torch
    
    gpu_info = check_gpu_compatibility()
    gpu_available = gpu_info.get('available', False)
    model_info = check_model_compatibility(model_path, gpu_available)
    
    # Determine overall compatibility
    overall_compatible = gpu_info.get('compatible', False) and model_info.get('compatible', False)
    if gpu_available:
        overall_compatible = True
    
    return {
        'gpu': gpu_info,
        'model': model_info,
        'overall_compatible': overall_compatible,
        'hardware': 'GPU' if gpu_available else 'CPU',
        'optimization_possible': gpu_info.get('optimization_level') in ['Optimized', 'Compatible'] and model_info.get('optimization_possible', False)
    }
