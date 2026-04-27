/* ============================================================
   Chart.js Initialization — AI Fitness Tracker
   ============================================================ */

'use strict';

// ── Global chart defaults ──────────────────────────────────────
Chart.defaults.color = '#94a3b8';
Chart.defaults.font.family = "'Inter', sans-serif";
Chart.defaults.font.size = 12;

// ── Colour palette ─────────────────────────────────────────────
const COLORS = {
  accent:  '#6366f1',
  green:   '#00f5a0',
  orange:  '#ff6b35',
  cyan:    '#00d4ff',
  pink:    '#f72585',
  yellow:  '#f59e0b',
};

const CATEGORY_COLORS = ['#6366f1', '#00f5a0', '#ff6b35', '#00d4ff', '#f72585'];


// ── Helper: gradient fill ──────────────────────────────────────
function makeGradient(ctx, color, alpha = 0.25) {
  const gradient = ctx.createLinearGradient(0, 0, 0, 250);
  gradient.addColorStop(0,   hexAlpha(color, alpha));
  gradient.addColorStop(1,   hexAlpha(color, 0));
  return gradient;
}

function hexAlpha(hex, alpha) {
  const r = parseInt(hex.slice(1,3),16);
  const g = parseInt(hex.slice(3,5),16);
  const b = parseInt(hex.slice(5,7),16);
  return `rgba(${r},${g},${b},${alpha})`;
}

// ── Calories line chart ────────────────────────────────────────
function initCaloriesChart(elementId, data) {
  const el = document.getElementById(elementId);
  if (!el || !data) return;
  const ctx = el.getContext('2d');

  new Chart(ctx, {
    type: 'line',
    data: {
      labels: data.labels,
      datasets: [{
        label: 'Calories burned',
        data: data.values,
        borderColor: COLORS.accent,
        borderWidth: 2.5,
        pointBackgroundColor: COLORS.accent,
        pointRadius: 3,
        pointHoverRadius: 6,
        fill: true,
        backgroundColor: makeGradient(ctx, COLORS.accent),
        tension: 0.4,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#16161f',
          borderColor: rgba(COLORS.accent, 0.3),
          borderWidth: 1,
          titleColor: '#f1f5f9',
          bodyColor: '#94a3b8',
          padding: 10,
          callbacks: {
            label: ctx => ` ${ctx.parsed.y.toLocaleString()} kcal`
          }
        }
      },
      scales: {
        x: {
          grid: { color: 'rgba(255,255,255,0.04)' },
          ticks: { maxTicksLimit: 8, color: '#64748b', font: { size: 11 } },
        },
        y: {
          grid: { color: 'rgba(255,255,255,0.04)' },
          ticks: { color: '#64748b', font: { size: 11 },
                   callback: v => v.toLocaleString() + ' kcal' },
          beginAtZero: true,
        }
      },
      interaction: { mode: 'index', intersect: false },
    }
  });
}

// ── Category doughnut chart ────────────────────────────────────
function initCategoryChart(elementId, data) {
  const el = document.getElementById(elementId);
  if (!el || !data || !data.labels.length) return;
  const ctx = el.getContext('2d');

  new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: data.labels,
      datasets: [{
        data: data.values,
        backgroundColor: CATEGORY_COLORS.slice(0, data.labels.length).map(c => hexAlpha(c, 0.8)),
        borderColor: CATEGORY_COLORS.slice(0, data.labels.length),
        borderWidth: 2,
        hoverOffset: 8,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '72%',
      plugins: {
        legend: {
          position: 'bottom',
          labels: {
            color: '#94a3b8',
            padding: 16,
            usePointStyle: true,
            pointStyleWidth: 8,
            font: { size: 12, weight: '500' }
          }
        },
        tooltip: {
          backgroundColor: '#16161f',
          borderColor: 'rgba(255,255,255,0.07)',
          borderWidth: 1,
          titleColor: '#f1f5f9',
          bodyColor: '#94a3b8',
          padding: 10,
          callbacks: {
            label: ctx => ` ${ctx.label}: ${ctx.parsed} sessions`
          }
        }
      }
    }
  });
}

// helper to avoid crashing on rgba() call
function rgba(hex, alpha) { return hexAlpha(hex, alpha); }

// ── Weekly bar chart (8-week comparison) ──────────────────────
function initWeeklyChart(elementId, data) {
  const el = document.getElementById(elementId);
  if (!el || !data) return;
  const ctx = el.getContext('2d');

  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: data.labels,
      datasets: [
        {
          label: 'Workouts',
          data: data.counts,
          backgroundColor: hexAlpha(COLORS.accent, 0.7),
          borderColor: COLORS.accent,
          borderWidth: 1,
          borderRadius: 6,
          yAxisID: 'y1',
        },
        {
          label: 'Calories',
          data: data.calories,
          backgroundColor: hexAlpha(COLORS.green, 0.5),
          borderColor: COLORS.green,
          borderWidth: 1,
          borderRadius: 6,
          type: 'line',
          tension: 0.4,
          yAxisID: 'y2',
          pointRadius: 3,
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'top',
          labels: { color: '#94a3b8', usePointStyle: true, padding: 16 }
        },
        tooltip: {
          backgroundColor: '#16161f',
          borderColor: 'rgba(255,255,255,0.07)',
          borderWidth: 1,
          titleColor: '#f1f5f9',
          bodyColor: '#94a3b8',
        }
      },
      scales: {
        x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#64748b' } },
        y1: {
          position: 'left',
          grid: { color: 'rgba(255,255,255,0.04)' },
          ticks: { color: '#64748b', stepSize: 1 },
          beginAtZero: true,
        },
        y2: {
          position: 'right',
          grid: { display: false },
          ticks: { color: '#64748b', callback: v => v + ' kcal' },
          beginAtZero: true,
        }
      }
    }
  });
}

// ── Animate numbers counter ────────────────────────────────────
function animateCounter(el, target, duration = 1000) {
  const start = performance.now();
  const update = (timestamp) => {
    const progress = Math.min((timestamp - start) / duration, 1);
    const ease = progress < 0.5
      ? 2 * progress * progress
      : -1 + (4 - 2 * progress) * progress;
    el.textContent = Math.round(ease * target).toLocaleString();
    if (progress < 1) requestAnimationFrame(update);
  };
  requestAnimationFrame(update);
}

// ── Score ring animation ────────────────────────────────────────
function animateScoreRing(score) {
  const ring = document.getElementById('score-ring-circle');
  if (!ring) return;
  const radius = ring.r.baseVal.value;
  const circumference = 2 * Math.PI * radius;
  ring.style.strokeDasharray = circumference;
  ring.style.strokeDashoffset = circumference;
  setTimeout(() => {
    ring.style.transition = 'stroke-dashoffset 1.5s cubic-bezier(0.4,0,0.2,1)';
    ring.style.strokeDashoffset = circumference - (score / 100) * circumference;
  }, 300);
}

// ── DOM Ready ──────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  // Animate stat counters
  document.querySelectorAll('[data-counter]').forEach(el => {
    const target = parseInt(el.dataset.counter, 10);
    if (!isNaN(target)) animateCounter(el, target);
  });

  // Score ring
  const scoreEl = document.getElementById('score-ring-circle');
  if (scoreEl) {
    const score = parseInt(scoreEl.dataset.score || '0', 10);
    animateScoreRing(score);
  }

  // Auto-dismiss alerts
  setTimeout(() => {
    document.querySelectorAll('.alert.auto-dismiss').forEach(a => {
      a.style.transition = 'opacity 0.5s';
      a.style.opacity = '0';
      setTimeout(() => a.remove(), 500);
    });
  }, 4000);

  // Exercise suggestions (workout form)
  const categorySelect = document.getElementById('category');
  const exerciseInput  = document.getElementById('exercise');
  const suggestionsDiv = document.getElementById('exercise-suggestions');

  if (categorySelect && suggestionsDiv && window.EXERCISE_SUGGESTIONS) {
    const updateSuggestions = () => {
      const cat = categorySelect.value;
      const items = EXERCISE_SUGGESTIONS[cat] || [];
      suggestionsDiv.innerHTML = '';
      items.forEach(name => {
        const pill = document.createElement('button');
        pill.type = 'button';
        pill.className = 'workout-pill me-2 mb-2';
        pill.textContent = name;
        pill.addEventListener('click', () => {
          exerciseInput.value = name;
          document.querySelectorAll('.workout-pill').forEach(p => p.classList.remove('active'));
          pill.classList.add('active');
        });
        suggestionsDiv.appendChild(pill);
      });
    };
    categorySelect.addEventListener('change', updateSuggestions);
    updateSuggestions();
  }
});
