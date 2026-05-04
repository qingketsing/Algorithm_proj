# 外卖配送路径优化系统 — Delivery Route Optimizer

基于**双向 Dijkstra** 和**全排列枚举**的配送路径优化算法，对 200 节点路网上的 10 个订单自动求解 4 种策略下的最优配送顺序，并通过 **Leaflet + OpenStreetMap** 进行可视化。

> 全部算法从零实现，零外部算法库依赖。

## 运行效果

- **灰色线网**：道路网络（实线=双向，虚线=单向）
- **绿色标记**：餐厅（骑手起点）
- **红色标记**：订单社区（10个，点击可看详情）
- **红色粗线**：当前策略的最优路径
- **右侧面板**：策略切换 + 耗时统计 + 送达顺序表

## 技术栈

| 层 | 技术 |
|---|---|
| 算法 | Python — 自实现双向 Dijkstra / Kruskal MST / Haversine / 排列枚举 |
| 后端 | FastAPI + Uvicorn + Pydantic v2 |
| 前端 | React 19 + TypeScript 6 + Vite 8 + react-leaflet 5 |
| 地图 | Leaflet + OpenStreetMap（免费瓦片，无需 API Key） |
| 部署 | Docker + Docker Compose + Nginx |

## 项目结构

```
Algorithm_proj/
├── backend/                          # Python FastAPI 后端
│   ├── Dockerfile
│   ├── requirements.txt              # 仅 3 个依赖
│   ├── app/
│   │   ├── main.py                   # FastAPI 入口 + CORS 中间件
│   │   ├── routers/api.py            # POST /api/generate, GET /api/health
│   │   ├── models/schemas.py         # Pydantic 数据模型
│   │   ├── services/route_service.py # 业务编排层
│   │   └── algorithm/                # 核心算法（4个文件）
│   │       ├── haversine.py           #   球面距离公式
│   │       ├── graph_generator.py     #   图生成（Kruskal MST）
│   │       ├── bidirectional_dijkstra.py # 双向最短路
│   │       └── route_optimizer.py     #   4策略枚举优化
│   └── tests/                        # 24 个单元测试
├── frontend/                         # React + Vite + TypeScript
│   ├── Dockerfile                    #   多阶段构建（Node → Nginx）
│   ├── nginx.conf                    #   SPA 回退 + API 代理
│   ├── vite.config.ts                #   开发代理到 localhost:8000
│   └── src/
│       ├── App.tsx                   #   顶层状态管理
│       ├── App.css                   #   响应式布局
│       ├── api/routeApi.ts           #   后端 API 调用
│       ├── types/index.ts            #   TypeScript 类型
│       └── components/
│           ├── MapView.tsx           #   Leaflet 地图容器
│           ├── NodeLayer.tsx         #   节点渲染（3种类型）
│           ├── EdgeLayer.tsx         #   路网渲染
│           ├── RouteLayer.tsx        #   最优路径高亮
│           ├── ControlPanel.tsx      #   策略选择 + 结果面板
│           └── LoadingBar.tsx        #   加载动画
├── docs/                             # 分角色详细文档
│   ├── 01-算法设计文档.md
│   ├── 02-后端实现文档.md
│   ├── 03-前端开发文档.md
│   └── 04-运维部署文档.md
├── docker-compose.yml
└── README.md
```

## 快速启动

### 方式一：Docker（推荐）

```bash
docker compose up
```

- 前端：http://localhost:3000
- 后端：http://localhost:8000
- 健康检查：http://localhost:8000/api/health

### 方式二：手动启动

**后端：**

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**前端：**

```bash
cd frontend
npm install
npx vite --port 3000
```

浏览器打开 http://localhost:3000，等待约 6 秒加载完成后即可交互。

### 运行测试

```bash
cd backend
pytest tests/ -v          # 24 个测试，全量运行约 18s
pytest tests/ -v -q       # 简洁模式
```

## API

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/generate` | 生成 200 节点路网 + 计算 4 策略最优路径 |
| GET | `/api/health` | 健康检查 |

**POST `/api/generate` 响应结构：**

```json
{
  "nodes": [{"id": 0, "type": "restaurant", "lat": 31.2, "lng": 121.4, "name": "restaurant_0"}, ...],
  "edges": [{"from_node": 0, "to_node": 5, "weight": 2.3, "is_bidirectional": true}, ...],
  "orders": [{"node_id": 3, "expected_time": 25.0, "is_priority": false, "deadline": null}, ...],
  "strategies": [
    {
      "strategy": "min_completion_time",
      "completion_time": 87.7,
      "total_wait": 436.5,
      "order_sequence": [5, 12, 3, ...],
      "full_path_coords": [[31.2, 121.4], ...],
      "total_distance_km": 43.9,
      "each_arrival": [3.0, 7.9, ...],
      "priority_met": null
    },
    ...
  ],
  "computation_time_ms": 5884
}
```

## 核心算法

### 图生成

- 200 个节点：1 餐厅 + 20 社区 + 179 路口，随机分布在 ~10km² 范围内
- Kruskal 最小生成树 + 随机补边 → 保证连通且每节点至少 3 条边
- 80% 边双向、20% 单向，权重 = Haversine 距离 / 30km/h × 60min
- 随机 10 个社区为订单，其中 1 个为优先级订单（含截止时间）

### 双向 Dijkstra

从起点和终点同时搜索，交替扩展较小队列，两者在中间相遇时停止。

- 时间复杂度约 O(√N·log N)（实际搜索节点约单向的一半）
- 剪枝：当前距离 ≥ 已知最佳路径时停止扩展
- 与标准 Dijkstra 一致性验证：随机图 ×10 对起终点，误差 < 0.001

### 四策略枚举优化

预计算 11 个关键节点的 55 对最短路径矩阵，然后枚举全部 10! = 3,628,800 种排列：

| 策略 | 目标 | 说明 |
|------|------|------|
| 1. 最小完成时间 | min(最后送达时间) | 骑手最快下班 |
| 2. 最小总等待 | min(Σ 各顾客等待) | 顾客体验最优 |
| 3. 优先级优先 | min(完成时间) 且 优先级 ≤ 截止时间 | 兜底：取违反量最小的排列 |
| 4. 均衡策略 | min(0.5×T/Tmin + 0.5×W/Wmin) | 兼顾效率与体验 |

**性能**：第一遍轻量扫描找 Tmin/Wmin（~1.5s），第二遍单循环评估全部 4 策略（~4.3s），总计约 5.9s。

### 策略 3 双轨逻辑

同时追踪可行解（满足截止时间）和不可行解（最小违反量），优先返回可行解；若不存在可行解则返回最好的不可行解并标记 `priority_met: false`。

## 分角色文档

| 角色 | 文档 |
|------|------|
| 算法设计 | [docs/01-算法设计文档.md](docs/01-算法设计文档.md) |
| 后端实现 | [docs/02-后端实现文档.md](docs/02-后端实现文档.md) |
| 前端开发 | [docs/03-前端开发文档.md](docs/03-前端开发文档.md) |
| 运维部署 | [docs/04-运维部署文档.md](docs/04-运维部署文档.md) |

## 验收清单

- [x] 200+ 节点，区分餐厅/社区/路口三种类型
- [x] 路网包含双向边和单向边
- [x] 4 种策略均可计算最优路径并在图上高亮
- [x] 策略 3 优先级订单在截止时间前送达（或显示警告）
- [x] 策略 4 结果区别于策略 1 和 2（均衡 ≠ 极端）
- [x] 切换策略即时更新路径和面板数据
- [x] 全部算法自实现，未使用外部路径规划 API
- [x] 支持 Docker 一键部署

## License

MIT
