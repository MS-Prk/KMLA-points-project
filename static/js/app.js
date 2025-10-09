/* global Chart */

const dashboardData = window.dashboardData || {};

function createLineChart(ctx, data) {
  const labels = data.map((item) => item.year_month);
  const positives = data.map((item) => item.positive);
  const negatives = data.map((item) => item.negative);
  const net = data.map((item) => item.net);

  return new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [
        {
          label: '상점',
          data: positives,
          borderColor: '#0f766e',
          fill: false,
        },
        {
          label: '벌점',
          data: negatives,
          borderColor: '#dc2626',
          fill: false,
        },
        {
          label: '순 점수',
          data: net,
          borderColor: '#4d6bfe',
          fill: false,
        },
      ],
    },
    options: {
      responsive: true,
      plugins: {
        legend: { position: 'bottom' },
      },
    },
  });
}

function createStackedChart(ctx, data) {
  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels: data.map((item) => item.year_month),
      datasets: [
        {
          label: '상점',
          data: data.map((item) => item.positive),
          backgroundColor: 'rgba(16, 185, 129, 0.7)',
        },
        {
          label: '벌점',
          data: data.map((item) => Math.abs(item.negative)),
          backgroundColor: 'rgba(239, 68, 68, 0.7)',
        },
      ],
    },
    options: {
      responsive: true,
      plugins: { legend: { position: 'bottom' } },
      scales: {
        x: { stacked: true },
        y: { stacked: true },
      },
    },
  });
}

function createPieChart(ctx, data, label) {
  return new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: Object.keys(data),
      datasets: [
        {
          label,
          data: Object.values(data),
          backgroundColor: [
            '#4d6bfe',
            '#f97316',
            '#0f766e',
            '#dc2626',
            '#8b5cf6',
          ],
        },
      ],
    },
    options: {
      plugins: { legend: { position: 'bottom' } },
    },
  });
}

function initCharts() {
  const monthlyTrendChart = document.getElementById('monthlyTrendChart');
  if (monthlyTrendChart && dashboardData.monthly) {
    createLineChart(monthlyTrendChart, dashboardData.monthly);
  }

  const stackedChart = document.getElementById('meritVsDemeritChart');
  if (stackedChart && dashboardData.monthly) {
    createStackedChart(stackedChart, dashboardData.monthly);
  }

  const monthlyDetail = document.getElementById('monthlyTrendDetail');
  if (monthlyDetail && dashboardData.monthly) {
    createLineChart(monthlyDetail, dashboardData.monthly);
  }

  const weekdayChart = document.getElementById('weekdayChart');
  if (weekdayChart && dashboardData.weekday) {
    const labels = Object.keys(dashboardData.weekday);
    const categories = new Set();
    labels.forEach((weekday) => {
      Object.keys(dashboardData.weekday[weekday]).forEach((cat) => categories.add(cat));
    });
    const categoryArr = Array.from(categories);
    const datasets = categoryArr.map((category, index) => ({
      label: category,
      data: labels.map((weekday) => dashboardData.weekday[weekday][category] || 0),
      backgroundColor: ['#4d6bfe', '#34d399', '#f97316', '#8b5cf6', '#facc15'][index % 5],
    }));

    new Chart(weekdayChart, {
      type: 'bar',
      data: { labels, datasets },
      options: {
        responsive: true,
        plugins: { legend: { position: 'bottom' } },
        scales: { x: { stacked: true }, y: { stacked: true } },
      },
    });
  }

  const meritPie = document.getElementById('meritPie');
  if (meritPie && dashboardData.merits) {
    createPieChart(meritPie, dashboardData.merits, '상점');
  }

  const demeritPie = document.getElementById('demeritPie');
  if (demeritPie && dashboardData.demerits) {
    createPieChart(demeritPie, dashboardData.demerits, '벌점');
  }

  const classDistributionChart = document.getElementById('classDistributionChart');
  if (classDistributionChart && dashboardData.classDistribution) {
    new Chart(classDistributionChart, {
      type: 'bar',
      data: {
        labels: dashboardData.classDistribution.map((_, index) => `${index + 1}번`),
        datasets: [
          {
            label: '순 점수',
            data: dashboardData.classDistribution,
            backgroundColor: '#4d6bfe',
          },
        ],
      },
      options: { plugins: { legend: { display: false } } },
    });
  }
}

function setupSearchFilter() {
  const searchInput = document.getElementById('searchInput');
  const table = document.getElementById('eventsTable');
  if (!searchInput || !table) return;
  const rows = Array.from(table.querySelectorAll('tbody tr'));
  searchInput.addEventListener('input', () => {
    const term = searchInput.value.toLowerCase();
    rows.forEach((row) => {
      const text = row.textContent.toLowerCase();
      row.style.display = text.includes(term) ? '' : 'none';
    });
  });
}

function setupEventStream() {
  if (!window.EventSource) return;
  const eventSource = new EventSource('/events/stream');
  eventSource.onmessage = (event) => {
    try {
      const payload = JSON.parse(event.data);
      if (payload.topic === 'events.updated' || payload.topic === 'aggregates.recomputed') {
        const refreshButton = document.querySelector('[data-action="refresh"]');
        if (refreshButton) {
          refreshButton.classList.add('btn--highlight');
          refreshButton.addEventListener('click', () => window.location.reload());
        }
      }
    } catch (error) {
      console.error(error);
    }
  };
}

document.addEventListener('DOMContentLoaded', () => {
  initCharts();
  setupSearchFilter();
  setupEventStream();
});
