# LearnFlow Agent 可清理清单

这份清单基于当前仓库实际扫描结果整理，只包含“明确可删、可重建、不属于源码主链路”的内容。

适用目标：

- 给项目瘦身
- 清理构建产物、依赖目录、缓存、日志
- 不动源码、文档、配置、迁移、测试

不在这份清单里的内容，默认不要直接删。

## 1. 当前项目可直接清理的目录

### 前端构建与依赖

- `frontend/.next/`
  - Next.js 构建产物
  - 删除后可通过 `npm run dev` 或 `npm run build` 重建
- `frontend/node_modules/`
  - 前端依赖目录
  - 删除后可通过 `npm install` 重建

### 后端缓存与本地环境

- `backend/.mypy_cache/`
  - mypy 缓存
- `backend/.pytest_cache/`
  - pytest 缓存
- `backend/.ruff_cache/`
  - ruff 缓存
- `backend/__pycache__/`
  - Python 字节码缓存
- `backend/.venv312/`
  - 本地 Python 虚拟环境
  - 删除后可通过 `py -3.12 -m venv .venv312` 和 `pip install -r requirements.txt` 重建

### 后端临时目录与日志

- `backend/tmp/`
  - 当前包含临时启动日志：
    - `uvicorn-8012.stderr.log`
    - `uvicorn-8012.stdout.log`
- `backend/logs/`
  - 当前包含历史调试日志：
    - `backend-debug-20260428-160655.err.log`
    - `backend-debug-20260428-160655.out.log`
    - `backend-debug-20260428-160706.job.log`
    - `backend-debug.err.log`
    - `backend-debug.out.log`

### 根目录临时缓存目录

这些目录不是项目源码目录，属于运行或测试过程中生成的临时缓存：

- `pytest-cache-files-5wy5iyoh/`
- `pytest-cache-files-8ypv0oe7/`
- `pytest-cache-files-b51f3zu0/`
- `pytest-cache-files-fv2h9xhc/`
- `pytest-cache-files-o1_3lii3/`
- `pytest-cache-files-zouse1bt/`

## 2. `Reference/` 下可直接清理的目录

`Reference/researchflow-agent/` 不是当前 LearnFlow Agent 的主源码，但你如果要保留它做工程参考，可以只清理其中的依赖和构建产物，不删参考源码本身。

### 前端构建与依赖

- `Reference/researchflow-agent/frontend/.next/`
- `Reference/researchflow-agent/frontend/node_modules/`

### 后端本地环境

- `Reference/researchflow-agent/backend/myvenv/`

### 参考项目日志

- `Reference/researchflow-agent/backend/uvicorn-smoke.err.log`
- `Reference/researchflow-agent/backend/uvicorn-smoke.out.log`

## 3. 建议的清理顺序

如果你想先做最安全的一轮清理，按这个顺序：

1. 删日志和临时目录
   - `backend/tmp/`
   - `backend/logs/`
   - 根目录 `pytest-cache-files-*`
2. 删缓存目录
   - `backend/.mypy_cache/`
   - `backend/.pytest_cache/`
   - `backend/.ruff_cache/`
   - `backend/__pycache__/`
3. 删前端构建产物
   - `frontend/.next/`
4. 需要大幅瘦身时，再删依赖和虚拟环境
   - `frontend/node_modules/`
   - `backend/.venv312/`
5. 如果你暂时不需要旧参考项目，再清理 `Reference/` 下的依赖和构建产物

## 4. 当前不要删的内容

这些内容即使看起来不常改，也不在“明确可删”范围内：

- `frontend/app/`
- `frontend/components/`
- `frontend/lib/`
- `backend/app/`
- `backend/alembic/`
- `docs/`
- `scripts/`
- `README.md`
- `ARCHITECTURE.md`
- `TASK_STATUS.md`
- `docker-compose.yml`
- `backend/.env`
- `.env.example`
- `Reference/researchflow-agent/` 的源码目录本身

## 5. 清理后的重建方式

如果你删掉的是依赖或虚拟环境，后续按下面方式恢复：

### 前端

```powershell
cd frontend
npm install
```

### 后端

```powershell
cd backend
py -3.12 -m venv .venv312
.\.venv312\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 运行时构建产物

- `frontend/.next/` 会在 `npm run dev` 或 `npm run build` 后自动重建
- `__pycache__/`、`.pytest_cache/`、`.mypy_cache/`、`.ruff_cache/` 会在对应工具再次运行后自动生成

## 6. 一句话结论

如果你现在只想做一轮低风险瘦身，先删这些就够了：

- `frontend/.next/`
- `frontend/node_modules/`
- `backend/.mypy_cache/`
- `backend/.pytest_cache/`
- `backend/.ruff_cache/`
- `backend/__pycache__/`
- `backend/tmp/`
- `backend/logs/`
- `backend/.venv312/`
- 根目录 `pytest-cache-files-*`
- `Reference/researchflow-agent/frontend/.next/`
- `Reference/researchflow-agent/frontend/node_modules/`
- `Reference/researchflow-agent/backend/myvenv/`
