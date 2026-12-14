import os, sys, traceback
sys.path.insert(0, os.getcwd())
from detection import Detector
import torch

p = r'.\models\model_final_IDI.pth'
print('resolved=', Detector._resolve_model_path(p))
print('exists=', os.path.exists(Detector._resolve_model_path(p)))
print('cuda_available=', torch.cuda.is_available())
try:
    d = Detector(p)
    print('OK device=', d.device)
    print('OK model_type=', type(d.model).__name__)
    print('OK model_path=', d.model_path)
except Exception:
    traceback.print_exc()
