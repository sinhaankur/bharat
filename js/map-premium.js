/* Premium choropleth enhancements for the money map (and any [data-choro] block).
   Additive, framework-free, loaded AFTER site.js. Reads the choropleth JSON that
   site.js already parses from the inline <script>, and the live DOM it renders.
   - follow-cursor tooltip showing district + the active metric's value (or "gap")
   - graduated legend with real min/max for the active metric
   All motion respects prefers-reduced-motion. */
(function () {
  'use strict';
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  document.querySelectorAll('[data-choro]').forEach(function (block) {
    var svg = block.querySelector('svg.mapsvg');
    var jsonEl = block.querySelector('script[type="application/json"]');
    var leg = block.querySelector('.legend');
    var chips = block.querySelector('.chips');
    if (!svg || !jsonEl) return;

    var C;
    try { C = JSON.parse(jsonEl.textContent); } catch (e) { return; }
    if (!C.metrics || !C.metrics.length) return;

    /* which metric is live? the pressed chip's label matches metric.n;
       fall back to the first metric. */
    function activeMetric() {
      if (chips) {
        var on = chips.querySelector('button[aria-pressed="true"]');
        if (on) {
          var label = (on.textContent || '').trim();
          var m = C.metrics.find(function (M) { return label.indexOf(M.n) !== -1; });
          if (m) return m;
        }
      }
      return C.metrics[0];
    }

    /* ---- tooltip ---- */
    var tip = document.createElement('div');
    tip.className = 'maptip';
    tip.setAttribute('aria-hidden', 'true');
    tip.innerHTML = '<div class="nm"></div><div class="vl"></div>';
    document.body.appendChild(tip);
    var tipNm = tip.querySelector('.nm'), tipVl = tip.querySelector('.vl');

    function valueFor(name) {
      var M = activeMetric();
      var raw = M.vals ? M.vals[name] : undefined;
      if (raw === undefined) return { label: M.n, gap: true };
      var pretty = (M.fmt && M.fmt[name] !== undefined) ? M.fmt[name] : raw.toLocaleString('en-IN');
      return { label: M.n, text: pretty };
    }

    function showTip(name, x, y) {
      var v = valueFor(name);
      tipNm.textContent = name;
      tipVl.innerHTML = v.gap
        ? v.label + ': <span class="gap">not sourced yet</span>'
        : v.label + ': ' + v.text;
      tip.style.left = x + 'px';
      tip.style.top = y + 'px';
      tip.classList.add('on');
    }
    function hideTip() { tip.classList.remove('on'); }

    svg.addEventListener('pointermove', function (e) {
      var t = e.target;
      if (t && t.classList && t.classList.contains('ch')) {
        var name = t.getAttribute('aria-label');
        if (name) showTip(name, e.clientX, e.clientY);
      } else {
        hideTip();
      }
    }, { passive: true });
    svg.addEventListener('pointerleave', hideTip, { passive: true });
    /* keyboard users: show the tooltip on focus, anchored to the district */
    svg.addEventListener('focusin', function (e) {
      var t = e.target;
      if (t && t.classList && t.classList.contains('ch')) {
        var r = t.getBoundingClientRect();
        showTip(t.getAttribute('aria-label'), r.left + r.width / 2, r.top + r.height / 2);
      }
    });
    svg.addEventListener('focusout', hideTip);

    /* ---- graduated legend with real numbers ---- */
    function fmtShort(n) {
      var a = Math.abs(n);
      if (a >= 1e7) return (n / 1e7).toFixed(a >= 1e8 ? 0 : 1) + ' cr';
      if (a >= 1e5) return (n / 1e5).toFixed(a >= 1e6 ? 0 : 1) + ' L';
      if (a >= 1e3) return (n / 1e3).toFixed(0) + 'k';
      return n.toLocaleString('en-IN');
    }
    function paintLegend() {
      if (!leg) return;
      var M = activeMetric();
      var vs = Object.values(M.vals || {}).filter(function (v) { return typeof v === 'number'; });
      if (!vs.length) return;
      var mn = Math.min.apply(null, vs), mx = Math.max.apply(null, vs);
      leg.innerHTML =
        '<div class="scale"><b>' + fmtShort(mn) + '</b><b>' + fmtShort(mx) + '</b></div>' +
        (M.note ? '<span class="ln">' + M.note + '</span>' : '');
    }

    /* repaint legend whenever the metric changes (chip click) */
    if (chips) {
      chips.addEventListener('click', function () {
        /* site.js flips aria-pressed synchronously on click, so read next frame */
        requestAnimationFrame(paintLegend);
      });
    }
    paintLegend();

    /* stagger the metric-switch repaint so districts settle like ink spreading */
    if (!reduce && chips) {
      svg.querySelectorAll('.st.ch').forEach(function (p, i) {
        try {
          var b = p.getBBox();
          /* left-to-right, top-to-bottom wavefront for the fill transition delay */
          p.style.setProperty('--w', Math.round((b.x * 0.6 + b.y * 0.9)));
        } catch (e) {}
      });
    }
  });
})();
