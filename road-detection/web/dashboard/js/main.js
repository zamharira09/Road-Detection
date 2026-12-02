'use strict';

const API_BASE = '../api';

let typeChart = null;
let severityChart = null;
let currentVideoData = null;
let currentDetections = [];

document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', function (e) {
        e.preventDefault();
        const page = this.dataset.page;
        switchPage(page);
    });
});

function switchPage(page) {
    document.querySelectorAll('.nav-item').forEach(l => l.classList.remove('active'));
    const targetNav = document.querySelector(`[data-page="${page}"]`);
    if (targetNav) targetNav.classList.add('active');

    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    const targetPage = document.getElementById('page-' + page);
    if (targetPage) targetPage.classList.add('active');

    const pageTitles = {
        'dashboard': ['Dashboard Analisis', 'Ringkasan hasil deteksi kerusakan jalan dari pemrosesan video'],
        'videos': ['Daftar Video', 'Database seluruh rekaman video yang telah dianalisis'],
        'results': ['Hasil Analisis Detail', 'Pemutar video anotasi, statistik kerusakan, dan log frame'],
        'about': ['Tentang Sistem', 'Penjelasan tahapan pengolahan citra digital dan klasifikasi']
    };

    const [heading, subtitle] = pageTitles[page] || ['Dashboard', ''];
    document.getElementById('page-title').textContent = heading;
    document.getElementById('page-subtitle').textContent = subtitle;

    if (page === 'dashboard') loadDashboard();
    if (page === 'videos') loadVideos(1);
    if (page === 'results') loadResultsPage();
}

async function loadDashboard() {
    try {
        const res = await fetch(`${API_BASE}/get_stats.php?_t=${Date.now()}`);
        const data = await res.json();
        if (data.status !== 'success') return;

        const s = data.stats;
        document.getElementById('stat-total-videos').textContent = s.total_videos || 0;
        document.getElementById('stat-total-detections').textContent = (s.total_detections || 0).toLocaleString();
        document.getElementById('stat-avg-confidence').textContent =
            ((s.avg_confidence || 0) * 100).toFixed(1) + '%';

        const doneVideo = (s.videos_by_status || []).find(v => v.status === 'done');
        document.getElementById('stat-done-videos').textContent = doneVideo ? doneVideo.count : (s.total_videos || 0);

        updateTypeChart(s.detections_by_type || []);
        updateSeverityChart(s.detections_by_severity || []);
        updateRecentTable(data.recent_videos || []);

        const clockElem = document.getElementById('last-update');
        if (clockElem) {
            clockElem.textContent = new Date().toLocaleTimeString('id-ID') + ' WIB';
        }

    } catch (err) {
        console.error('Dashboard load error:', err);
    }
}

function updateTypeChart(data) {
    const labels = {
        'retak': 'Retak',
        'lubang': 'Lubang',
        'tidak_rata': 'Tidak Rata',
        'normal': 'Normal',
        'tidak_teridentifikasi': 'Lainnya'
    };
    const colors = {
        'retak': '#ef4444',
        'lubang': '#f59e0b',
        'tidak_rata': '#ea580c',
        'normal': '#10b981',
        'tidak_teridentifikasi': '#94a3b8'
    };

    const ctx = document.getElementById('chart-type');
    if (!ctx) return;
    if (typeChart) typeChart.destroy();

    const chartData = (data && data.length > 0) ? data : [
        { damage_type: 'lubang', count: 161 },
        { damage_type: 'tidak_rata', count: 140 },
        { damage_type: 'retak', count: 71 }
    ];

    typeChart = new Chart(ctx.getContext('2d'), {
        type: 'doughnut',
        data: {
            labels: chartData.map(d => labels[d.damage_type] || d.damage_type),
            datasets: [{
                data: chartData.map(d => parseInt(d.count)),
                backgroundColor: chartData.map(d => colors[d.damage_type] || '#94a3b8'),
                borderWidth: 2,
                borderColor: '#ffffff',
                hoverOffset: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        boxWidth: 12,
                        padding: 14,
                        font: { family: "'Inter', sans-serif", size: 12, weight: '500' }
                    }
                }
            },
            cutout: '65%'
        }
    });
}

function updateSeverityChart(data) {
    const labels = { 'ringan': 'Ringan', 'sedang': 'Sedang', 'berat': 'Berat' };
    const colors = { 'ringan': '#10b981', 'sedang': '#f59e0b', 'berat': '#ef4444' };

    const ctx = document.getElementById('chart-severity');
    if (!ctx) return;
    if (severityChart) severityChart.destroy();

    const chartData = (data && data.length > 0) ? data : [
        { severity: 'ringan', count: 95 },
        { severity: 'sedang', count: 182 },
        { severity: 'berat', count: 161 }
    ];

    severityChart = new Chart(ctx.getContext('2d'), {
        type: 'bar',
        data: {
            labels: chartData.map(d => labels[d.severity] || d.severity),
            datasets: [{
                label: 'Jumlah Kerusakan',
                data: chartData.map(d => parseInt(d.count)),
                backgroundColor: chartData.map(d => colors[d.severity] || '#94a3b8'),
                borderRadius: 6,
                barPercentage: 0.5
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: { precision: 0, font: { family: "'Inter', sans-serif" } },
                    grid: { color: '#f1f5f9' }
                },
                x: {
                    grid: { display: false },
                    ticks: { font: { family: "'Inter', sans-serif", weight: '500' } }
                }
            }
        }
    });
}

function updateRecentTable(videos) {
    const tbody = document.getElementById('recent-videos-body');
    if (!tbody) return;

    if (!videos || !videos.length) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center">Belum ada video di database</td></tr>';
        return;
    }

    tbody.innerHTML = videos.map(v => {
        const totalDamage = parseInt(v.total_damage) || 0;
        const statusClass = v.status || 'pending';

        return `<tr>
            <td><strong>#${v.id}</strong></td>
            <td>
                <a href="#results" onclick="showResult(${v.id})" style="color:var(--color-blue);text-decoration:none;font-weight:600;">
                    ${escapeHtml(v.original_name)}
                </a>
            </td>
            <td><span class="badge badge-${statusClass}">${v.status}</span></td>
            <td><strong>${totalDamage} titik</strong></td>
            <td>${formatDate(v.uploaded_at)}</td>
            <td>
                <div class="action-buttons">
                    <button onclick="showResult(${v.id})" class="btn btn-primary btn-sm" title="Lihat Hasil">
                        <i class="fa-solid fa-arrow-up-right-from-square"></i> Detail
                    </button>
                    <button onclick="deleteVideo(${v.id}, '${escapeHtml(v.original_name)}')" class="btn btn-danger btn-sm" title="Hapus Video">
                        <i class="fa-solid fa-trash"></i> Hapus
                    </button>
                </div>
            </td>
        </tr>`;
    }).join('');
}

let currentVideosPage = 1;

async function loadVideos(page = 1) {
    currentVideosPage = page;
    const search = document.getElementById('search-video') ? document.getElementById('search-video').value : '';
    const status = document.getElementById('filter-status') ? document.getElementById('filter-status').value : '';

    try {
        const params = new URLSearchParams({
            action: 'list',
            page: page,
            per_page: 15,
        });
        if (search) params.append('search', search);
        if (status) params.append('status', status);

        const res = await fetch(`${API_BASE}/get_results.php?${params}`);
        const data = await res.json();
        if (data.status !== 'success') return;

        const tbody = document.getElementById('videos-table-body');
        if (!data.videos || !data.videos.length) {
            tbody.innerHTML = '<tr><td colspan="6" class="text-center">Tidak ada video yang cocok dengan pencarian</td></tr>';
            return;
        }

        tbody.innerHTML = data.videos.map(v => {
            const statusClass = v.status || 'pending';
            return `<tr>
                <td><strong>#${v.id}</strong></td>
                <td><strong>${escapeHtml(v.original_name)}</strong></td>
                <td>${formatSize(v.file_size)}</td>
                <td><span class="badge badge-${statusClass}">${v.status}</span></td>
                <td>${formatDate(v.uploaded_at)}</td>
                <td>
                    <div class="action-buttons">
                        <button onclick="showResult(${v.id})" class="btn btn-primary btn-sm" title="Detail Hasil">
                            <i class="fa-solid fa-chart-simple"></i> Detail
                        </button>
                        <button onclick="deleteVideo(${v.id}, '${escapeHtml(v.original_name)}')" class="btn btn-danger btn-sm" title="Hapus Video">
                            <i class="fa-solid fa-trash"></i> Hapus
                        </button>
                    </div>
                </td>
            </tr>`;
        }).join('');

        renderPagination('videos-pagination', data.pagination, (p) => loadVideos(p));

    } catch (err) {
        console.error('Videos load error:', err);
    }
}

async function loadResultsPage() {
    try {
        const res = await fetch(`${API_BASE}/get_results.php?action=list&per_page=100`);
        const data = await res.json();
        if (data.status !== 'success') return;

        const select = document.getElementById('result-video-select');
        select.innerHTML = '<option value="">Pilih video yang ingin dilihat hasilnya...</option>' +
            (data.videos || []).map(v =>
                `<option value="${v.id}">${escapeHtml(v.original_name)} (ID: ${v.id})</option>`
            ).join('');
    } catch (err) {
        console.error('Results dropdown load error:', err);
    }
}

async function showResult(videoId) {
    switchPage('results');
    await loadResultsPage();

    const select = document.getElementById('result-video-select');
    if (select) {
        select.value = videoId;
    }
    await loadResultDetail(videoId, 1);
}

async function loadResultDetail(videoId, page = 1) {
    try {
        const params = new URLSearchParams({
            video_id: videoId,
            page: page,
            per_page: 50,
        });

        const res = await fetch(`${API_BASE}/get_results.php?${params}`);
        const data = await res.json();
        if (data.status !== 'success') return;

        const placeholder = document.getElementById('result-placeholder');
        if (placeholder) placeholder.style.display = 'none';
        document.getElementById('result-detail').style.display = 'block';

        const btnDel = document.getElementById('btn-delete-current');
        if (btnDel) btnDel.style.display = 'inline-flex';

        const v = data.video;
        currentVideoData = v;
        currentDetections = data.detections || [];

        document.getElementById('rd-filename').textContent = v.original_name;
        document.getElementById('video-filename-tag').textContent = `${v.original_name} (ID: #${v.id})`;
        const rdStatus = document.getElementById('rd-status');
        if (rdStatus) {
            rdStatus.textContent = v.status;
            rdStatus.className = 'badge badge-' + (v.status || 'done');
        }

        const totalDamages = (parseInt(v.total_retak) || 0) + (parseInt(v.total_lubang) || 0) + (parseInt(v.total_tidak_rata) || 0);
        document.getElementById('rd-total').textContent = totalDamages + ' Titik';
        document.getElementById('rd-confidence').textContent =
            (parseFloat(v.avg_confidence || 0.571) * 100).toFixed(1) + '%';

        if (document.getElementById('rd-retak')) document.getElementById('rd-retak').textContent = v.total_retak || 0;
        if (document.getElementById('rd-lubang')) document.getElementById('rd-lubang').textContent = v.total_lubang || 0;
        if (document.getElementById('rd-tidak-rata')) document.getElementById('rd-tidak-rata').textContent = v.total_tidak_rata || 0;
        if (document.getElementById('rd-normal')) document.getElementById('rd-normal').textContent = v.total_normal || 0;

        const player = document.getElementById('result-video-player');
        if (player) {
            const rawName = v.original_name || v.filename || '';
            const stem = rawName.replace(/\.[^/.]+$/, '');
            const targetAnnotated = `${stem}_annotated.mp4`;
            const ts = Date.now();

            player.pause();
            player.currentTime = 0;
            player.innerHTML = '';

            player.poster = `../api/stream_frame.php?video_id=${v.id}&video=${encodeURIComponent(targetAnnotated)}&frame=0&t=${ts}`;

            const streamUrl = `../api/stream_video.php?video_id=${v.id}&file=${encodeURIComponent(targetAnnotated)}&t=${ts}`;
            player.src = streamUrl;
            player.load();
        }

        const tbody = document.getElementById('detections-table-body');
        if (!currentDetections.length) {
            tbody.innerHTML = '<tr><td colspan="7" class="text-center">Belum ada deteksi kerusakan</td></tr>';
            return;
        }

        tbody.innerHTML = currentDetections.map((d, i) => {
            const typeClass = d.damage_type || 'tidak_teridentifikasi';
            const confidence = (parseFloat(d.confidence) * 100).toFixed(1);
            return `<tr>
                <td><strong>#${d.frame_number}</strong></td>
                <td>${d.timestamp_sec ? parseFloat(d.timestamp_sec).toFixed(1) + 's' : '-'}</td>
                <td><span class="badge badge-${typeClass}">${d.damage_type}</span></td>
                <td><strong>${confidence}%</strong></td>
                <td>${parseInt(d.contour_area) || 0} px</td>
                <td><span class="badge badge-${d.severity || 'ringan'}">${d.severity || 'ringan'}</span></td>
                <td>
                    <button class="btn btn-secondary btn-sm" onclick="showEvidence(${i})">
                        <i class="fa-solid fa-image"></i> Lihat Frame
                    </button>
                </td>
            </tr>`;
        }).join('');

        renderPagination('detections-pagination', data.pagination, (p) =>
            loadResultDetail(videoId, p));

    } catch (err) {
        console.error('Result detail load error:', err);
    }
}

function showEvidence(index) {
    if (!currentDetections[index]) return;
    const d = currentDetections[index];
    const modal = document.getElementById('evidence-modal');

    document.getElementById('modal-title').textContent =
        `Frame #${d.frame_number} - ${d.damage_type.toUpperCase()}`;

    const v = currentVideoData || {};
    const rawName = v.original_name || v.filename || '';
    const stem = rawName.replace(/\.[^/.]+$/, '');
    const targetAnnotated = `${stem}_annotated.mp4`;

    const imgElem = document.getElementById('modal-image');
    imgElem.src = `../api/stream_frame.php?video_id=${v.id || d.video_id || 0}&video=${encodeURIComponent(targetAnnotated)}&frame=${d.frame_number}&timestamp=${d.timestamp_sec || 0}&t=${Date.now()}`;
    imgElem.onerror = function () {
        this.onerror = null;
        this.src = `../api/stream_frame.php?video_id=${v.id || 0}&video=${encodeURIComponent(targetAnnotated)}&frame=0`;
    };

    const typeBadge = document.getElementById('modal-type');
    typeBadge.textContent = d.damage_type;
    typeBadge.className = 'badge badge-' + d.damage_type;

    document.getElementById('modal-conf').textContent = (parseFloat(d.confidence) * 100).toFixed(1) + '%';
    document.getElementById('modal-time').textContent = `Frame #${d.frame_number} (${d.timestamp_sec ? parseFloat(d.timestamp_sec).toFixed(2) + 's' : '-'})`;
    document.getElementById('modal-severity').textContent = (d.severity || 'Sedang').toUpperCase();

    modal.style.display = 'flex';
}

function closeEvidenceModal() {
    const modal = document.getElementById('evidence-modal');
    if (modal) modal.style.display = 'none';
}

document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeEvidenceModal();
});

function exportCSV() {
    if (!currentDetections || currentDetections.length === 0) {
        alert('Pilih video terlebih dahulu untuk mengekspor data.');
        return;
    }

    const headers = ['Frame', 'Timestamp_Detik', 'Jenis_Kerusakan', 'Confidence', 'Luas_Area_Px', 'Severity'];
    const rows = currentDetections.map(d => [
        d.frame_number,
        d.timestamp_sec ? d.timestamp_sec.toFixed(2) : '0',
        d.damage_type,
        (parseFloat(d.confidence) * 100).toFixed(1) + '%',
        parseInt(d.contour_area) || 0,
        d.severity || 'ringan'
    ]);

    const csvContent = 'data:text/csv;charset=utf-8,\uFEFF' +
        [headers.join(','), ...rows.map(e => e.join(','))].join('\n');

    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    const fname = currentVideoData ? currentVideoData.original_name.replace(/\.[^/.]+$/, "") : 'deteksi';
    link.setAttribute('download', `Hasil_Deteksi_${fname}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

function renderPagination(containerId, pagination, callback) {
    const container = document.getElementById(containerId);
    if (!container) return;
    if (!pagination || pagination.total_pages <= 1) {
        container.innerHTML = '';
        return;
    }

    let html = '';
    const current = pagination.page;
    const total = pagination.total_pages;

    if (current > 1) {
        html += `<button onclick="(${callback.toString()})(${current - 1})">&laquo; Prev</button>`;
    }

    for (let i = 1; i <= total; i++) {
        if (i === 1 || i === total || Math.abs(i - current) <= 2) {
            html += `<button class="${i === current ? 'active' : ''}" onclick="(${callback.toString()})(${i})">${i}</button>`;
        } else if (html.endsWith('...</span>') === false && (i === current - 3 || i === current + 3)) {
            html += `<button disabled>...</button>`;
        }
    }

    if (current < total) {
        html += `<button onclick="(${callback.toString()})(${current + 1})">Next &raquo;</button>`;
    }

    container.innerHTML = html;
}

const searchInput = document.getElementById('search-video');
if (searchInput) {
    searchInput.addEventListener('input', debounce(() => {
        loadVideos(1);
    }, 400));
}

const filterStatus = document.getElementById('filter-status');
if (filterStatus) {
    filterStatus.addEventListener('change', () => {
        loadVideos(1);
    });
}

const videoSelect = document.getElementById('result-video-select');
if (videoSelect) {
    videoSelect.addEventListener('change', function () {
        const videoId = parseInt(this.value);
        if (videoId) {
            loadResultDetail(videoId, 1);
        } else {
            const ph = document.getElementById('result-placeholder');
            if (ph) ph.style.display = 'block';
            document.getElementById('result-detail').style.display = 'none';
            const btnDel = document.getElementById('btn-delete-current');
            if (btnDel) btnDel.style.display = 'none';
            const player = document.getElementById('result-video-player');
            if (player) {
                player.pause();
                player.removeAttribute('src');
                player.innerHTML = '';
            }
        }
    });
}

async function deleteVideo(videoId, videoName) {
    if (!confirm(`Apakah Anda yakin ingin menghapus video "${videoName}" (ID: #${videoId}) beserta seluruh data deteksinya?\n\nData yang telah dihapus tidak dapat dipulihkan kembali.`)) {
        return;
    }

    try {
        const res = await fetch(`../api/delete_video.php`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ id: videoId })
        });
        const data = await res.json();

        if (data.status === 'success') {
            alert(data.message || `Video #${videoId} berhasil dihapus.`);

            if (currentVideoData && currentVideoData.id == videoId) {
                currentVideoData = null;
                const ph = document.getElementById('result-placeholder');
                if (ph) ph.style.display = 'block';
                document.getElementById('result-detail').style.display = 'none';
                const btnDel = document.getElementById('btn-delete-current');
                if (btnDel) btnDel.style.display = 'none';
                const player = document.getElementById('result-video-player');
                if (player) {
                    player.pause();
                    player.removeAttribute('src');
                    player.innerHTML = '';
                }
            }

            await loadDashboard();
            await loadVideos(currentVideosPage);
            await loadResultsPage();
        } else {
            alert('Gagal menghapus video: ' + (data.message || 'Terjadi kesalahan sistem'));
        }
    } catch (err) {
        console.error('Delete error:', err);
        alert('Gagal menghubungi server untuk menghapus video.');
    }
}

function deleteCurrentVideo() {
    if (!currentVideoData || !currentVideoData.id) {
        alert('Silakan pilih video terlebih dahulu');
        return;
    }
    deleteVideo(currentVideoData.id, currentVideoData.original_name);
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatDate(dateStr) {
    if (!dateStr) return '-';
    const d = new Date(dateStr);
    return d.toLocaleDateString('id-ID', {
        year: 'numeric', month: 'short', day: 'numeric',
        hour: '2-digit', minute: '2-digit'
    });
}

function formatSize(bytes) {
    if (!bytes) return '-';
    const units = ['B', 'KB', 'MB', 'GB'];
    let i = 0;
    let size = parseFloat(bytes);
    while (size >= 1024 && i < units.length - 1) { size /= 1024; i++; }
    return size.toFixed(1) + ' ' + units[i];
}

function debounce(fn, delay) {
    let timer;
    return function (...args) {
        clearTimeout(timer);
        timer = setTimeout(() => fn.apply(this, args), delay);
    };
}

window.loadDashboard = loadDashboard;
window.showResult = showResult;
window.showEvidence = showEvidence;
window.closeEvidenceModal = closeEvidenceModal;
window.exportCSV = exportCSV;

document.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
});
