# 并行：map / starmap / spawn

## `.remote`

```python
result = f.remote(1)  # 阻塞直到返回
```

## `.map` — 数据并行

```python
for r in f.map(range(1000)):
    ...
# 自动扩很多容器
```

## `.starmap`

```python
list(add.starmap([(1,2), (3,4)]))  # → [3, 7]
```

## `.spawn` + FunctionCall

```python
call = f.spawn(x)   # 立即返回
...
print(call.get())   # 稍后再取
```

示例：`apps/06_map_spawn.py` → `modal run apps/06_map_spawn.py`
