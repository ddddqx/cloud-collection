/* ==========================================
   云朵收集馆 · Cloud Collection JS
   多人共享版 — 通过 API 与后端通信
   ========================================== */

// ==========================================
// 云朵类型配置
// ==========================================
const CLOUD_TYPES = {
  cumulus: { label: '积云', icon: '☀️', desc: '蓬松如棉花糖' },
  stratus: { label: '层云', icon: '🌫️', desc: '铺满天空的薄纱' },
  cirrus:  { label: '卷云', icon: '🪶', desc: '轻盈如羽毛' },
  nimbus:  { label: '雨云', icon: '🌧️', desc: '满载雨水的厚重云层' },
  other:   { label: '其他', icon: '✨', desc: '独特而美丽' }
};

// ==========================================
// 状态
// ==========================================
let photos = [];
let currentFilter = 'all';
let currentLightboxIndex = -1;

const API_BASE = '/api';

// ==========================================
// DOM 引用
// ==========================================
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

const galleryGrid    = $('#galleryGrid');
const emptyState     = $('#emptyState');
const filterTabs     = $('#filterTabs');
const addModal       = $('#addModal');
const addForm        = $('#addForm');
const modalClose     = $('#modalClose');
const navAddBtn      = $('#navAddBtn');
const photoUrlInput  = $('#photoUrl');
const photoFileInput = $('#photoFile');
const lightbox       = $('#lightbox');
const lightboxImg    = $('#lightboxImg');
const lightboxTitle  = $('#lightboxTitle');
const lightboxType   = $('#lightboxType');
const lightboxNote   = $('#lightboxNote');
const lightboxClose  = $('#lightboxClose');
const lightboxPrev   = $('#lightboxPrev');
const lightboxNext   = $('#lightboxNext');
const deleteBtn      = $('#deleteBtn');
const totalCountEl   = $('#totalCount');
const categoryCountEl = $('#categoryCount');
// 管理员弹窗
const adminModal     = $('#adminModal');
const adminForm      = $('#adminForm');
const adminPassword  = $('#adminPassword');
const adminModalClose = $('#adminModalClose');

// ==========================================
// API 工具函数
// ==========================================
async function apiGet(path) {
  const res = await fetch(`${API_BASE}${path}`);
  return res.json();
}

async function apiPost(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    body
  });
  return res.json();
}

async function apiDelete(path) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: 'DELETE'
  });
  return res.json();
}

// ==========================================
// Toast 通知
// ==========================================
function showToast(message, type = 'success') {
  const container = $('#toastContainer');
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 3000);
}

// ==========================================
// 核心功能
// ==========================================

// 加载照片列表
async function loadPhotos() {
  try {
    const params = currentFilter === 'all' ? '' : `?type=${currentFilter}`;
    const data = await apiGet(`/photos${params}`);
    if (data.ok) {
      photos = data.photos;
    } else {
      photos = [];
    }
  } catch (e) {
    console.error('加载失败:', e);
    photos = [];
    showToast('无法连接到服务器，请确认服务已启动', 'error');
  }
  renderGallery();
}

// 渲染网格
function renderGallery() {
  if (photos.length === 0) {
    galleryGrid.innerHTML = '';
    emptyState.classList.add('visible');
    updateStats();
    return;
  }
  emptyState.classList.remove('visible');

  galleryGrid.innerHTML = photos.map((photo, idx) => {
    const typeInfo = CLOUD_TYPES[photo.type] || CLOUD_TYPES.other;
    const title = photo.title || '无标题';
    return `
      <div class="photo-card" data-index="${idx}" onclick="openLightbox(${idx})">
        <span class="card-type-badge">${typeInfo.icon} ${typeInfo.label}</span>
        <img src="${photo.src}" alt="${title}" loading="lazy">
        <div class="card-overlay">
          <div class="card-title">${title}</div>
          <div class="card-type"><span>${typeInfo.icon}</span> ${typeInfo.label}</div>
        </div>
      </div>
    `;
  }).join('');

  updateStats();
}

// 更新统计
function updateStats() {
  totalCountEl.textContent = photos.length;
  // 从所有已加载照片（而非仅过滤后）统计分类数
  const types = new Set(photos.map(p => p.type));
  categoryCountEl.textContent = types.size;
}

// 切换分类筛选
async function setFilter(type) {
  currentFilter = type;
  $$('.filter-tab').forEach(tab => {
    tab.classList.toggle('active', tab.dataset.filter === type);
  });
  await loadPhotos();
}

// ==========================================
// Lightbox
// ==========================================
function openLightbox(index) {
  if (index < 0 || index >= photos.length) return;
  currentLightboxIndex = index;
  const photo = photos[index];
  const typeInfo = CLOUD_TYPES[photo.type] || CLOUD_TYPES.other;

  lightboxImg.src = photo.src;
  lightboxTitle.textContent = photo.title || '无标题';
  lightboxType.textContent = `${typeInfo.icon} ${typeInfo.label} · ${typeInfo.desc}`;
  lightboxNote.textContent = photo.note || '';
  deleteBtn.dataset.id = photo.id;

  lightboxNote.style.display = photo.note ? 'block' : 'none';

  lightbox.classList.add('active');
  document.body.style.overflow = 'hidden';
}

function closeLightbox() {
  lightbox.classList.remove('active');
  document.body.style.overflow = '';
}

function prevPhoto() {
  if (currentLightboxIndex > 0) {
    openLightbox(currentLightboxIndex - 1);
  }
}

function nextPhoto() {
  if (currentLightboxIndex < photos.length - 1) {
    openLightbox(currentLightboxIndex + 1);
  }
}

// 打开管理员删除弹窗
function openAdminModal() {
  adminPassword.value = '';
  adminModal.classList.add('active');
  document.body.style.overflow = 'hidden';
  adminPassword.focus();
}

function closeAdminModal() {
  adminModal.classList.remove('active');
  document.body.style.overflow = '';
}

// 执行删除
async function deletePhoto(id, password) {
  try {
    const data = await apiDelete(`/photos/${id}?password=${encodeURIComponent(password)}`);
    if (data.ok) {
      showToast('✅ 照片已删除', 'success');
      closeAdminModal();
      closeLightbox();
      await loadPhotos();
    } else {
      showToast(`❌ ${data.error}`, 'error');
    }
  } catch (e) {
    showToast('❌ 删除失败: 网络错误', 'error');
  }
}

// ==========================================
// 添加照片
// ==========================================
function openAddModal() {
  addModal.classList.add('active');
  document.body.style.overflow = 'hidden';
  photoUrlInput.value = '';
  photoFileInput.value = '';
  $('#photoTitle').value = '';
  $('#photoNote').value = '';
  $('#cloudType').value = 'cumulus';
}

function closeAddModal() {
  addModal.classList.remove('active');
  document.body.style.overflow = '';
}

async function submitAddPhoto(e) {
  e.preventDefault();

  const url = photoUrlInput.value.trim();
  const file = photoFileInput.files[0];
  const type = $('#cloudType').value;
  const title = $('#photoTitle').value.trim();
  const note = $('#photoNote').value.trim();

  if (!url && !file) {
    showToast('请提供照片链接或选择本地图片', 'error');
    return;
  }

  const formData = new FormData();
  formData.append('type', type);
  formData.append('title', title);
  formData.append('note', note);

  if (file) {
    formData.append('file', file);
  } else {
    formData.append('url', url);
  }

  try {
    const data = await apiPost('/photos', formData);
    if (data.ok) {
      showToast('☁️ 云朵已收录！', 'success');
      closeAddModal();
      await loadPhotos();
    } else {
      showToast(`❌ ${data.error}`, 'error');
    }
  } catch (e) {
    showToast('❌ 上传失败: 网络错误', 'error');
  }
}

// ==========================================
// 事件绑定
// ==========================================

// 分类筛选
filterTabs.addEventListener('click', (e) => {
  const tab = e.target.closest('.filter-tab');
  if (!tab) return;
  setFilter(tab.dataset.filter);
});

// 添加浮窗
navAddBtn.addEventListener('click', (e) => {
  e.preventDefault();
  openAddModal();
});
modalClose.addEventListener('click', closeAddModal);
addModal.addEventListener('click', (e) => {
  if (e.target === addModal) closeAddModal();
});
addForm.addEventListener('submit', submitAddPhoto);

// Lightbox 事件
lightboxClose.addEventListener('click', closeLightbox);
lightbox.addEventListener('click', (e) => {
  if (e.target === lightbox) closeLightbox();
});
lightboxPrev.addEventListener('click', prevPhoto);
lightboxNext.addEventListener('click', nextPhoto);

// 删除按钮 → 打开管理员弹窗
deleteBtn.addEventListener('click', () => {
  openAdminModal();
});

// 管理员弹窗
adminModalClose.addEventListener('click', closeAdminModal);
adminModal.addEventListener('click', (e) => {
  if (e.target === adminModal) closeAdminModal();
});
adminForm.addEventListener('submit', (e) => {
  e.preventDefault();
  const id = deleteBtn.dataset.id;
  const pwd = adminPassword.value.trim();
  if (!pwd) {
    showToast('请输入管理员密码', 'error');
    return;
  }
  deletePhoto(id, pwd);
});

// 键盘导航
document.addEventListener('keydown', (e) => {
  if (lightbox.classList.contains('active')) {
    if (e.key === 'Escape') closeLightbox();
    if (e.key === 'ArrowLeft') prevPhoto();
    if (e.key === 'ArrowRight') nextPhoto();
  }
  if (addModal.classList.contains('active') && e.key === 'Escape') {
    closeAddModal();
  }
  if (adminModal.classList.contains('active') && e.key === 'Escape') {
    closeAdminModal();
  }
});

// Header 滚动阴影
window.addEventListener('scroll', () => {
  const header = $('.header');
  header.classList.toggle('scrolled', window.scrollY > 20);
});

// ==========================================
// Toast 容器（确保页面中有）
// ==========================================
(function ensureToastContainer() {
  if (!$('#toastContainer')) {
    const div = document.createElement('div');
    div.id = 'toastContainer';
    div.className = 'toast-container';
    document.body.appendChild(div);
  }
})();

// ==========================================
// 初始化
// ==========================================
loadPhotos();
