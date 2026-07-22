# ---
# GPU 矩阵探测：L40S / A100-40GB / A100-80GB / A10G / L4 / T4
#
# 运行:
#   modal run apps/14_gpu_matrix.py --which L40S
#   modal run apps/14_gpu_matrix.py --which A100-40GB
#   modal run apps/14_gpu_matrix.py --which ALL
# ---
"""换账号后第一件事：测清哪些 GPU 能申请。

常见限制:
  - 未绑支付 → 高端卡报 payment method
  - 地区/库存 → Resource unavailable
  - 免费额度 → 仅部分 GPU

seachenxyt 实测（2026-07）: L40S / A100-40GB / A100-80GB / A10G 均可。
"""

import modal

app = modal.App("modal101-gpu-matrix")

torch_image = modal.Image.debian_slim(python_version="3.12").uv_pip_install(
    "torch==2.5.1"
)

# 显示名 → Modal gpu= 字符串
GPU_SPECS = {
    "L40S": "L40S",
    "A100": "A100",
    "A100-40GB": "A100-40GB",
    "A100-80GB": "A100-80GB",
    "A10G": "A10G",
    "L4": "L4",
    "T4": "T4",
}


def _info(requested: str) -> dict:
    import torch

    ok = torch.cuda.is_available()
    out = {
        "requested": requested,
        "cuda": ok,
        "name": torch.cuda.get_device_name(0) if ok else None,
        "vram_gb": None,
        "cc": None,
    }
    if ok:
        props = torch.cuda.get_device_properties(0)
        out["vram_gb"] = round(props.total_memory / 1024**3, 1)
        out["cc"] = ".".join(str(x) for x in torch.cuda.get_device_capability(0))
    return out


@app.function(image=torch_image, gpu="L40S", timeout=300)
def probe_l40s():
    return _info("L40S")


@app.function(image=torch_image, gpu="A100", timeout=300)
def probe_a100():
    return _info("A100")


@app.function(image=torch_image, gpu="A100-40GB", timeout=300)
def probe_a100_40():
    return _info("A100-40GB")


@app.function(image=torch_image, gpu="A100-80GB", timeout=300)
def probe_a100_80():
    return _info("A100-80GB")


@app.function(image=torch_image, gpu="A10G", timeout=300)
def probe_a10g():
    return _info("A10G")


@app.function(image=torch_image, gpu="L4", timeout=300)
def probe_l4():
    return _info("L4")


@app.function(image=torch_image, gpu="T4", timeout=300)
def probe_t4():
    return _info("T4")


PROBES = {
    "L40S": probe_l40s,
    "A100": probe_a100,
    "A100-40GB": probe_a100_40,
    "A100-80GB": probe_a100_80,
    "A10G": probe_a10g,
    "L4": probe_l4,
    "T4": probe_t4,
}


@app.local_entrypoint()
def main(which: str = "L40S"):
    which = which.upper()
    # 允许 a100-40gb 这种写法
    key = which if which in PROBES else which.replace("_", "-")
    if which == "ALL":
        targets = list(PROBES.keys())
    elif key in PROBES:
        targets = [key]
    else:
        raise SystemExit(f"未知 GPU {which}，可选: {list(PROBES)} 或 ALL")

    ok_list = []
    fail_list = []
    for g in targets:
        fn = PROBES[g]
        print(f"--- probing {g} ---")
        try:
            info = fn.remote()
            print(info)
            if info.get("cuda"):
                ok_list.append(g)
            else:
                fail_list.append((g, "cuda=False"))
        except Exception as e:
            msg = str(e)
            if len(msg) > 300:
                msg = msg[:300] + "..."
            print(f"FAIL {g}: {type(e).__name__}: {msg}")
            fail_list.append((g, msg))

    print("======== SUMMARY ========")
    print("OK:", ok_list)
    print("FAIL:", [x[0] for x in fail_list])
    for g, m in fail_list:
        print(f"  - {g}: {m[:120]}")
