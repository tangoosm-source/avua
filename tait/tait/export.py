import json
import os
import sys
import numpy as np
import torch
from .model import Tait

def export(checkpoint_dir: str):
    config = json.load(open(os.path.join(checkpoint_dir, "config.json")))
    model = Tait(**config)
    model.load_state_dict(torch.load(os.path.join(checkpoint_dir, "tait.pt"), map_location="cpu"))
    
    weights = {k.replace(".", "_"): v.numpy().astype(np.float32) for k, v in model.state_dict().items()}
    np.savez_compressed(os.path.join(checkpoint_dir, "tait_weights.npz"), **weights)
    print(f"Agirliklar kaydedildi: {checkpoint_dir}/tait_weights.npz")

if __name__ == "__main__":
    export(sys.argv[1] if len(sys.argv) > 1 else "checkpoints")
