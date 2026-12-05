# 刻のカケラ: 歩き確認（walk_story.py）の道さがし（2026-12-05）
#   ナビメッシュは置いていないので、今の時代の当たり判定（見える物 = Visibility のレイとカプセル）を調べながら、
#   格子（既定 1m）の A* で「カエデが歩いて行ける道」を探す。時代ごとに表示と当たり判定が切り替わるので、プレイ中の世界で毎回調べる
#   つなぎ方（エッジ）:
#     walk … 段差 45cm まで（坂は 45 度くらいまで）
#     jump … 45〜110cm 上がる（ジャンプは約 196cm 上がる）
#     drop … 45cm〜9m 下がる（飛び降り。落ちても傷は受けない作り）
#   1 コマに使う時間を区切って少しずつ探す（plan() はジェネレータ。None を返すあいだは途中）
import heapq
import math
import time

import unreal

V = unreal.Vector
VIS = unreal.TraceTypeQuery.ECC_VISIBILITY
NODBG = unreal.DrawDebugTrace.NONE

NEI8 = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
        (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]


class Nav:
    R = 34.0          # カプセルの半径（カエデは 35）
    HH = 88.0         # カプセルの半分の高さ（90）
    HH2 = 63.0        # 横に動かして調べるときの半分の高さ（足もとの段差 50cm より上の体だけを見る: 床 +50 〜 +176）
    STEP = 45.0       # 上がれる段差（CharacterMovement の max_step_height）
    JUMP = 110.0      # 跳んで上がる高さの上限
    DROP = 900.0      # 飛び降りる高さの上限
    SLOPE_NZ = 0.70   # 立てる面の法線の z（約 45 度）

    def __init__(self, world, ignore, cell=100.0):
        self.w = world
        self.ignore = list(ignore)
        self.cell = float(cell)
        self.fcache = {}
        self.ecache = {}
        self.scache = {}          # 横に動かすカプセル（行きと帰りで同じなので、向きを問わずにしまう）
        self.blocked = set()      # 歩いてみて通れなかったつなぎ（(ix, iy) の組）
        self.queries = 0

    # ------------------------------------------------------------------ 当たり判定
    def _prune(self):
        """無視するアクタのうち、消えたもの（倒した敵など）を外す。消えたアクタを渡すとトレースが TypeError になる"""
        keep = []
        for a in self.ignore:
            try:
                if unreal.SystemLibrary.is_valid(a):
                    a.get_name()
                    keep.append(a)
            except Exception:
                pass
        self.ignore = keep

    def _line(self, a, b):
        try:
            return unreal.SystemLibrary.line_trace_single(self.w, a, b, VIS, False, self.ignore, NODBG, True)
        except Exception:
            self._prune()
            return unreal.SystemLibrary.line_trace_single(self.w, a, b, VIS, False, self.ignore, NODBG, True)

    def _capsule(self, a, b, hh):
        try:
            return unreal.SystemLibrary.capsule_trace_single(self.w, a, b, self.R, hh, VIS, False, self.ignore, NODBG, True)
        except Exception:
            self._prune()
            return unreal.SystemLibrary.capsule_trace_single(self.w, a, b, self.R, hh, VIS, False, self.ignore, NODBG, True)

    def trace_down(self, x, y, ztop, zbot):
        self.queries += 1
        r = self._line(V(x, y, ztop), V(x, y, zbot))
        if not r:
            return None
        t = r.to_tuple()
        if not t[0]:
            return None
        if t[1] or t[2] < 1e-4:
            return False          # 始点が物の中
        return (t[4].z, t[7].z)

    def sweep(self, a, b, hh=None):
        """カプセルを a から b へ動かして、当たった物の (位置, 法線, アクタ名, 始点が中か) を返す（当たらなければ None）"""
        self.queries += 1
        r = self._capsule(a, b, hh or self.HH2)
        if not r:
            return None
        t = r.to_tuple()
        if not t[0]:
            return None
        name = t[9].get_name() if t[9] else "?"
        return (t[4], t[7], name, bool(t[1]))

    def floor(self, x, y, zref):
        """(x, y) の、高さ zref から行ける床（zref + 跳べる高さ より下、飛び降りられる高さより上）。(z, 法線z) / None / False（物の中）"""
        key = (int(round(x / 25.0)), int(round(y / 25.0)), int(math.floor(zref / 60.0)))
        if key in self.fcache:
            return self.fcache[key]
        res = self.trace_down(x, y, zref + self.JUMP + 40.0, zref - self.DROP)
        self.fcache[key] = res
        return res

    def ground_at(self, x, y, z, up=300.0, down=3000.0):
        """その場の床（立っている位置を決めるとき用。上が物なら、もっと上から）"""
        for u in (up, 1200.0, 3000.0):
            res = self.trace_down(x, y, z + u, z - down)
            if res:
                return res
        return None

    # ------------------------------------------------------------------ つなぎ
    def edge(self, a, bx, by):
        """床の点 a=(x, y, z) から、隣の (bx, by) へ。(種類, 床の z, 足す重み) か None"""
        ax, ay, za = a
        key = (int(round(ax / 25.0)), int(round(ay / 25.0)), int(round(za / 20.0)), int(round(bx / 25.0)), int(round(by / 25.0)))
        if key in self.ecache:
            return self.ecache[key]
        res = self._edge(a, bx, by)
        self.ecache[key] = res
        return res

    def _edge(self, a, bx, by):
        ax, ay, za = a
        # 床の形を 4 分の 1 ずつ見る（前の点の高さから次の点を探すので、橋の上と下を取り違えない）。
        #   階段（1 段 15〜25cm）は「歩く」、45cm を超える段は「跳ぶ」、1.5m を超えて下がる所は「飛び降り」
        #   平らな所（真ん中と先が同じ高さで、面がほぼ水平）は 2 点だけで決める（調べる数が半分ほどになる）
        fm = self.floor((ax + bx) * 0.5, (ay + by) * 0.5, za)
        fe = self.floor(bx, by, za) if fm else None
        if fm and fe and abs(fm[0] - za) < 8.0 and abs(fe[0] - za) < 8.0 and fm[1] > 0.97 and fe[1] > 0.97:
            zs = [za, fm[0], fe[0]]
            f = fe
        else:
            zs = [za]
            zref = za
            f = None
            for t in (0.25, 0.5, 0.75, 1.0):
                f = self.floor(ax + (bx - ax) * t, ay + (by - ay) * t, zref)
                if not f:
                    return None
                zs.append(f[0])
                zref = f[0]
        zb, nzb = f
        if nzb < self.SLOPE_NZ:
            return None
        ups = [q - p for p, q in zip(zs, zs[1:])]
        max_up = max(ups)
        if max_up > self.JUMP:
            return None
        hi = max(zs)
        kind, extra = "walk", 0.0
        big_drop = max(0.0, -min(ups))
        if max_up > self.STEP:
            kind, extra = "jump", 3.0
        elif big_drop > 150.0:
            kind, extra = "drop", 1.5 * big_drop / 100.0
        top = hi + self.STEP + 5.0 + self.HH2
        # 横に動かす（段差の上の高さで）。行きと帰りは同じなので使い回す
        ka, kb = (int(round(ax / 25.0)), int(round(ay / 25.0))), (int(round(bx / 25.0)), int(round(by / 25.0)))
        skey = (min(ka, kb), max(ka, kb), int(round(top / 10.0)))
        hit = self.scache.get(skey)
        if hit is None:
            hit = self.sweep(V(ax, ay, top), V(bx, by, top)) is not None
            self.scache[skey] = hit
        if hit:
            return None
        if kind == "jump":
            # その場で跳べる高さがあるか
            if self.sweep(V(ax, ay, za + self.STEP + 5.0 + self.HH2), V(ax, ay, top)):
                return None
        if kind == "drop":
            # 降りる途中に物がないか
            if self.sweep(V(bx, by, top), V(bx, by, zb + self.STEP + 5.0 + self.HH2)):
                return None
        return (kind, zb, extra)

    # ------------------------------------------------------------------ 探す
    def plan(self, start, goal, goal_r, max_nodes=90000, budget=0.006, weight=1.35, out=None):
        """start=(x, y, z 足もと), goal=(x, y), goal_r=2D の半径。ジェネレータ: 途中は None、終わると out に結果を入れて止まる
        budget は 1 コマに使う秒（数か、毎回呼んで秒を返す関数。コマの重さに合わせて変えるとき）
        out["path"] = [(x, y, z, kind), ...]（kind は、その点へ入るときのつなぎ）/ out["ok"] / out["nodes"] / out["best"] = いちばん近づけた点"""
        out = out if out is not None else {}
        c = self.cell
        gx, gy = goal
        sx, sy, sz = start
        t0 = time.perf_counter()
        tstart = t0

        def h(x, y):
            return max(0.0, math.hypot(x - gx, y - gy) - goal_r) / c

        # 始まりの格子点: 今いる所に近い 9 点のうち、床があり今の位置から行ける点
        ix0, iy0 = int(round(sx / c)), int(round(sy / c))
        heap = []
        nodes, came, gbest = {}, {}, {}
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            x, y = (ix0 + dx) * c, (iy0 + dy) * c
            f = self.floor(x, y, sz)
            if not f or abs(f[0] - sz) > self.STEP + 20.0:
                continue
            top = max(sz, f[0]) + self.STEP + 5.0 + self.HH2
            if self.sweep(V(sx, sy, top), V(x, y, top)):
                continue
            k = (ix0 + dx, iy0 + dy, int(round(f[0] / 40.0)))
            nodes[k] = (x, y, f[0])
            came[k] = (None, "walk")
            g0 = math.hypot(x - sx, y - sy) / c
            gbest[k] = g0
            heapq.heappush(heap, (g0 + weight * h(x, y), g0, k))
        if not heap and not out.get("_retry"):
            # 始まりの床が見つからない（跳んでいる・段の上）: 真下の床から探し直す
            g = self.ground_at(sx, sy, sz)
            if g and abs(g[0] - sz) > 1.0:
                out["_retry"] = True
                yield from self.plan((sx, sy, g[0]), goal, goal_r, max_nodes, budget, weight, out)
                return
        closed = set()
        best = (1e18, None)
        n = 0
        bud = budget() if callable(budget) else budget
        while heap:
            if time.perf_counter() - t0 > bud:
                yield None
                t0 = time.perf_counter()
                bud = budget() if callable(budget) else budget
            f_, g, k = heapq.heappop(heap)
            if k in closed:
                continue
            closed.add(k)
            n += 1
            x, y, z = nodes[k]
            d = math.hypot(x - gx, y - gy)
            if d < best[0]:
                best = (d, k)
            if d <= goal_r:
                out.update(self._finish(k, nodes, came, True, n, tstart, best))
                return
            if n > max_nodes:
                break
            ix, iy, _ = k
            for dx, dy, dc in NEI8:
                if ((ix, iy), (ix + dx, iy + dy)) in self.blocked:
                    continue
                e = self.edge((x, y, z), (ix + dx) * c, (iy + dy) * c)
                if not e:
                    continue
                kind, zb, extra = e
                kb = (ix + dx, iy + dy, int(round(zb / 40.0)))
                if kb in closed:
                    continue
                ng = g + dc + extra
                if ng < gbest.get(kb, 1e18):
                    gbest[kb] = ng
                    came[kb] = (k, kind)
                    nodes[kb] = ((ix + dx) * c, (iy + dy) * c, zb)
                    heapq.heappush(heap, (ng + weight * h(nodes[kb][0], nodes[kb][1]), ng, kb))
        out.update(self._finish(best[1], nodes, came, False, n, tstart, best))

    def _finish(self, k, nodes, came, ok, n, tstart, best):
        path = []
        while k is not None:
            x, y, z = nodes[k]
            pk, kind = came[k]
            path.append((x, y, z, kind))
            k = pk
        path.reverse()
        return {"path": path, "ok": ok, "nodes": n, "sec": time.perf_counter() - tstart, "best_d": best[0], "queries": self.queries}

    def block(self, a, b):
        """歩いてみて通れなかったつなぎを、次の探しでは使わない"""
        c = self.cell
        ka = (int(round(a[0] / c)), int(round(a[1] / c)))
        kb = (int(round(b[0] / c)), int(round(b[1] / c)))
        self.blocked.add((ka, kb))
        self.blocked.add((kb, ka))
