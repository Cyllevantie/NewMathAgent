/*! chart2d v1 — 16Web-demo 零依赖 2D 交互图表工具（Canvas 2D）
 * 源文件 skills/16Web-demo/assets/chart2d.js；可按需内联进 demo.html。
 * 契约：零外链、无时钟/随机数、不出现 HTML 标签字面量；严格满足 DPR 幂等。
 */
var Chart2D = (function () {
  'use strict';

  var _cache = {};

  function _idKey(elOrId) {
    if (typeof elOrId === 'string') return elOrId.replace(/^#/, '');
    return elOrId && elOrId.id ? elOrId.id : '';
  }

  function _resolve(elOrId) {
    if (typeof elOrId === 'string') {
      return document.getElementById(elOrId.replace(/^#/, ''));
    }
    return elOrId;
  }

  function _fin(v) {
    return typeof v === 'number' && isFinite(v);
  }

  function _clamp(v, lo, hi) {
    return v < lo ? lo : (v > hi ? hi : v);
  }

  /**
   * 幂等初始化并返回绘图上下文。
   * 尺寸表键一律归一化为裸 id，避免按 '#id' 查表失败导致连乘 dpr。
   */
  function setup(elOrId, w, h, bg) {
    var cv = _resolve(elOrId);
    if (!cv) return null;
    var key = _idKey(elOrId) || ('__anon_' + w + 'x' + h);
    var rec = _cache[key];
    if (!rec) {
      var dpr = _clamp(typeof window !== 'undefined' && window.devicePixelRatio ? window.devicePixelRatio : 1, 1, 2);
      cv.width = Math.round(w * dpr);
      cv.height = Math.round(h * dpr);
      rec = { w: w, h: h, dpr: dpr };
      _cache[key] = rec;
    }
    var ctx = cv.getContext('2d');
    ctx.setTransform(rec.dpr, 0, 0, rec.dpr, 0, 0);
    ctx.clearRect(0, 0, rec.w, rec.h);
    if (bg) {
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, rec.w, rec.h);
    }
    return { cv: cv, ctx: ctx, w: rec.w, h: rec.h, dpr: rec.dpr };
  }

  /** 生成 1-2-5 整洁刻度，避免小数乱步长。 */
  function niceTicks(min, max, targetCount) {
    if (!_fin(min) || !_fin(max)) return [0];
    if (max <= min) return [min];
    var count = Math.max(2, targetCount || 5);
    var span = max - min;
    var raw = span / (count - 1);
    var mag = Math.pow(10, Math.floor(Math.log(raw) / Math.LN10));
    var norm = raw / mag;
    var step = (norm <= 1 ? 1 : (norm <= 2 ? 2 : (norm <= 5 ? 5 : 10))) * mag;
    var start = Math.ceil(min / step - 1e-9) * step;
    var out = [];
    for (var v = start; v <= max + step * 1e-6; v += step) {
      out.push(Math.round(v * 1e9) / 1e9);
    }
    return out;
  }

  function fmt(v, digits) {
    if (v === null || v === undefined || !_fin(v)) return '—';
    return Number(v).toFixed(digits === undefined ? 2 : digits);
  }

  function _lerpRgb(a, b, t) {
    t = _clamp(t, 0, 1);
    return [
      Math.round(a[0] + (b[0] - a[0]) * t),
      Math.round(a[1] + (b[1] - a[1]) * t),
      Math.round(a[2] + (b[2] - a[2]) * t)
    ];
  }

  /** 发散色阶插值：负值向 lowRgb，正值向 highRgb，0 为 midRgb。 */
  function heatColor(val, vmax, lowRgb, midRgb, highRgb) {
    var lim = _fin(vmax) && vmax > 0 ? vmax : 1;
    var t = _clamp(val / lim, -1, 1);
    var rgb = t < 0 ? _lerpRgb(midRgb, lowRgb, -t) : _lerpRgb(midRgb, highRgb, t);
    return 'rgb(' + rgb[0] + ',' + rgb[1] + ',' + rgb[2] + ')';
  }

  /** 将鼠标事件坐标映射到逻辑像素坐标系。 */
  function relXY(cv, ev, logicalW, logicalH) {
    var r = cv.getBoundingClientRect();
    var rw = r.width || logicalW || 1;
    var rh = r.height || logicalH || 1;
    return {
      x: (ev.clientX - r.left) * ((logicalW || rw) / rw),
      y: (ev.clientY - r.top) * ((logicalH || rh) / rh)
    };
  }

  /**
   * 简单标签避让：靠右自动左翻，垂直方向错峰防重叠。
   * items: [{ x, y, text, ... }], bounds: { left, right, top, bottom, flipMargin, minDy }
   */
  function placeLabels(items, bounds) {
    var b = bounds || {};
    var top = b.top != null ? b.top : 14;
    var bottom = b.bottom != null ? b.bottom : 340;
    var right = b.right != null ? b.right : 600;
    var flipMargin = b.flipMargin != null ? b.flipMargin : 130;
    var minDy = b.minDy != null ? b.minDy : 15;
    var minDx = b.minDx != null ? b.minDx : 115;

    var sorted = items.slice().sort(function (a, c) {
      return a.y - c.y || c.x - a.x;
    });
    var placed = [];
    for (var i = 0; i < sorted.length; i++) {
      var it = sorted[i];
      var onLeft = it.x > right - flipMargin;
      var lx = it.x + (onLeft ? -10 : 10);
      var ly = _clamp(it.y + 4, top, bottom);
      for (var k = 0; k < placed.length; k++) {
        if (Math.abs(placed[k].ly - ly) < minDy && Math.abs(placed[k].lx - lx) < minDx) {
          ly = _clamp(placed[k].ly + minDy + 1, top, bottom);
        }
      }
      var res = { item: it, lx: lx, ly: ly, align: onLeft ? 'right' : 'left' };
      placed.push(res);
    }
    return placed;
  }

  return {
    version: 'chart2d v1',
    setup: setup,
    niceTicks: niceTicks,
    fmt: fmt,
    heatColor: heatColor,
    relXY: relXY,
    placeLabels: placeLabels
  };
})();
