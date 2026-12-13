import os
import json
import torch
from torch.utils.data import Dataset, DataLoader
from .model import Tait, PRESETS

class CharDataset(Dataset):
    def __init__(self, text, block_size, stoi):
        self.data = [stoi[c] for c in text if c in stoi]
        self.block_size = block_size
    def __len__(self):
        return len(self.data) - self.block_size
    def __getitem__(self, idx):
        chunk = self.data[idx : idx + self.block_size + 1]
        return torch.tensor(chunk[:-1], dtype=torch.long), torch.tensor(chunk[1:], dtype=torch.long)

def main():
    data_path = os.environ.get("TAIT_DATA", "data/corpus.txt")
    out_dir = os.environ.get("TAIT_OUT", "checkpoints")
    preset_name = os.environ.get("TAIT_PRESET", "large")
    os.makedirs(out_dir, exist_ok=True)

    resume_path = os.path.join(out_dir, "train_state.pt")
    resume = os.path.exists(resume_path)

    text = open(data_path, "r", encoding="utf-8").read()
    vocab = sorted(list(set(text)))
    stoi = {c: i for i, c in enumerate(vocab)}
    
    json.dump({"vocab": vocab}, open(os.path.join(out_dir, "vocab.json"), "w", encoding="utf-8"))
    config = {"vocab_size": len(vocab), **PRESETS[preset_name]}
    json.dump(config, open(os.path.join(out_dir, "config.json"), "w"))

    loader = DataLoader(CharDataset(text, config["block_size"], stoi), batch_size=32, shuffle=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    
    model = Tait(**config).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-4)
    
    start_epoch = 0
    if resume:
        state = torch.load(resume_path, map_location=device)
        model.load_state_dict(state["model"])
        opt.load_state_dict(state["opt"])
        start_epoch = state["epoch"] + 1
        print(f"[RESUME] Epoch {start_epoch} den devam ediliyor.")

    epochs = int(os.environ.get("TAIT_EPOCHS", "10"))
    for epoch in range(start_epoch, epochs):
        model.train()
        total_loss = 0
        for x, y in loader:
            x, y = x.to(device), y.to(device)
            _, loss = model(x, y)
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            total_loss += loss.item()
        
        avg_loss = total_loss / len(loader)
        print(f"Epoch {epoch+1}/{epochs} | Loss: {avg_loss:.4f}")
        
        torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "epoch": epoch}, resume_path)
        torch.save(model.state_dict(), os.path.join(out_dir, "tait.pt"))

if __name__ == "__main__":
    main()
