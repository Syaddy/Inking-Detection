import os, sys, traceback
sys._MEIPASS = r'.\dist\Inking_Detection_1\_internal'
print('MEIPASS=', sys._MEIPASS)
project_root = os.getcwd()
print('cwd=', project_root)

# mimic the frozen app path resolution
p = os.path.normpath(os.path.join(sys._MEIPASS, 'models', 'model_final_IDI.pth'))
print('compiled_path=', p)
print('exists=', os.path.exists(p))

try:
    import torch
    print('cuda_available=', torch.cuda.is_available())
    sys.path.insert(0, os.getcwd())
    from detection import Detector
    d = Detector(p)
    print('OK device=', d.device)
    print('OK model_type=', type(d.model).__name__)
    print('OK model_path=', d.model_path)
except Exception:
    traceback.print_exc()
