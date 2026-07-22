# GPU 账号探测（seachenxyt）

## 切换 token 后结论

**L40S 可用。**

```text
{'requested_gpu': 'L40S', 'cuda_available': True, 'device_name': 'NVIDIA L40S'}
```

此前旧账号报错：`Please add a payment method to use L40S GPU functions.`  
新 profile `seachenxyt` **无此限制**（以你当前账单/计划为准，若再次出现以 dashboard 为准）。

## 自测命令

```bash
modal run apps/14_gpu_matrix.py --which L40S
modal run apps/14_gpu_matrix.py --which ALL
```

## 应用默认 GPU

| 文件 | GPU |
|------|-----|
| `03_llm_openai_api.py` | L40S |
| `03b_llm_vllm_docker.py` | L40S |
| `14_gpu_matrix.py` | 矩阵探测 |

## 若再次失败

| 错误关键词 | 处理 |
|------------|------|
| payment method | 绑卡 / 升级计划 |
| Resource unavailable | 换区或换卡型 A10G/L4/T4 |
| Out of capacity | 重试或降配 |

改代码里 `GPU = "A10G"` 后 `modal deploy`。
