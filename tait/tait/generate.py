import json
import os
import sys
import numpy as np

def layernorm(x, w, b, eps=1e-5):
    mean = x.mean(axis=-1, keepdims=True)
    var = x.var(axis=-1, keepdims=True)
    return (x - mean) / np.sqrt(var + eps) * w + b

def gelu(x):
    return 0.5 * x * (1 + np.tanh(0.7978845608 * (x + 0.044715 * x**3)))

def linear(x, w):
    return x @ w.T

def softmax(x):
    x = x - x.max(axis=-1, keepdims=True)
    e = np.exp(x)
    return e / e.sum(axis=-1, keepdims=True)

def attention(x, weights, prefix, n_head):
    B, T, C = x.shape
    q, k, v = np.split(linear(x, weights[f"{prefix}_attn_c_attn_weight"]), 3, axis=-1)
    head_dim = C // n_head
    q = q.reshape(B, T, n_head, head_dim).transpose(0, 2, 1, 3)
    k = k.reshape(B, T, n_head, head_dim).transpose(0, 2, 1, 3)
    v = v.reshape(B, T, n_head, head_dim).transpose(0, 2, 1, 3)
    
    att = (q @ k.transpose(0, 1, 3, 2)) / np.sqrt(head_dim)
    mask = np.triu(np.ones((T, T)), k=1).astype(bool)
    att = np.where(mask[None, None, :, :], -1e10, att)
    att = softmax(att)
    
    y = (att @ v).transpose(0, 2, 1, 3).reshape(B, T, C)
    return linear(y, weights[f"{prefix}_attn_c_proj_weight"])

def generate(prompt, max_tokens=80):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    config = json.load(open(os.path.join(base_dir, "config.json")))
    vocab = json.load(open(os.path.join(base_dir, "vocab.json")))["vocab"]
    stoi = {c: i for i, c in enumerate(vocab)}
    itos = {i: c for c, i in enumerate(vocab)}
    weights = dict(np.load(os.path.join(base_dir, "tait_weights.npz")))
    
    tokens = [stoi.get(c, 0) for c in prompt] or [0]
    
    for _ in range(max_tokens):
        x = np.array([tokens[-config["block_size"]:]])
        T = x.shape[1]
        
        h = weights["tok_emb_weight"][x] + weights["pos_emb_weight"][np.arange(T)][None, :, :]
        
        for i in range(config["n_layer"]):
            ln1 = layernorm(h, weights[f"blocks_{i}_ln_1_weight"], weights[f"blocks_{i}_ln_1_bias"])
            h = h + attention(ln1, weights, f"blocks_{i}_attn", config["n_head"])
            ln2 = layernorm(h, weights[f"blocks_{i}_ln_2_weight"], weights[f"blocks_{i}_ln_2_bias"])
            ff = gelu(linear(ln2, weights[f"blocks_{i}_mlp_c_fc_weight"]))
            h = h + linear(ff, weights[f"blocks_{i}_mlp_c_proj_weight"])
            
        h = layernorm(h, weights["ln_f_weight"], weights["ln_f_bias"])
        logits = linear(h, weights["lm_head_weight"])[0, -1, :] / 0.8
        
        kth = np.partition(logits, -20)[-20]
        logits = np.where(logits < kth, -1e10, logits)
        probs = softmax(logits)
        
        next_tok = int(np.random.choice(len(probs), p=probs))
        tokens.append(next_tok)
        
    return "".join(itos[t] for t in tokens)

if __name__ == "__main__":
    prompt = sys.argv[1] if len(sys.argv) > 1 else "Merhaba"
    print(generate(prompt))
