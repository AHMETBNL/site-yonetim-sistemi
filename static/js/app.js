document.addEventListener('DOMContentLoaded', function () {
    // Güvenlik panelinde giriş tipine göre plaka alanını yönetme
    const girisTipiSelect = document.getElementById('id_giris_tipi');
    const plakaGroup = document.getElementById('plaka-field-group');
    const plakaInput = document.getElementById('id_plaka');

    function updatePlakaVisibility() {
        if (!girisTipiSelect || !plakaGroup || !plakaInput) return;
        const isArac = girisTipiSelect.value === 'arac';
        plakaGroup.style.display = isArac ? '' : 'none';
        plakaInput.required = isArac;
        if (!isArac) {
            plakaInput.value = '';
        }
    }

    if (girisTipiSelect) {
        updatePlakaVisibility();
        girisTipiSelect.addEventListener('change', updatePlakaVisibility);
    }

    if (plakaInput) {
        plakaInput.addEventListener('input', function () {
            this.value = this.value.toUpperCase();
        });
    }

    // Yönetici kullanıcı ekleme formunda daire alanını yalnızca "Site Sakini" için aktif tutma
    const roleSelect = document.getElementById('id_role');
    const daireGroup = document.getElementById('kullanici-daire-group');
    if (roleSelect && daireGroup) {
        function toggleDaireGroup() {
            daireGroup.style.display = roleSelect.value === 'sakin' ? '' : 'none';
        }
        toggleDaireGroup();
        roleSelect.addEventListener('change', toggleDaireGroup);
    }

    // 160 daireli seçim kutuları için istemci tarafı Blok Filtresi
    const blockFilters = document.querySelectorAll('[data-block-filter-target]');
    blockFilters.forEach(function (filterSelect) {
        const targetSelector = filterSelect.getAttribute('data-block-filter-target');
        const targetSelect = document.querySelector(targetSelector);
        if (!targetSelect) return;

        function applyBlockFilter() {
            const seciliBlok = filterSelect.value;
            let selectedStillVisible = false;

            Array.from(targetSelect.options).forEach(function (opt) {
                if (!opt.value) {
                    opt.hidden = false;
                    opt.disabled = false;
                    return;
                }
                const optBlok = opt.getAttribute('data-blok') || opt.textContent.split(' - ')[0].trim();
                const matches = !seciliBlok || optBlok === seciliBlok;
                opt.hidden = !matches;
                opt.disabled = !matches;
                if (opt.selected && matches) {
                    selectedStillVisible = true;
                }
            });

            if (targetSelect.value && !selectedStillVisible) {
                targetSelect.value = '';
            }
        }

        filterSelect.addEventListener('change', applyBlockFilter);
        applyBlockFilter();
    });

    // Çözüm Notunu Düzenle Bootstrap Modal bağlayıcısı
    const cozumNotuModal = document.getElementById('cozumNotuModal');
    if (cozumNotuModal) {
        cozumNotuModal.addEventListener('show.bs.modal', function (event) {
            const triggerBtn = event.relatedTarget;
            if (!triggerBtn) return;

            const editUrl = triggerBtn.getAttribute('data-edit-url') || '';
            const arizaBaslik = triggerBtn.getAttribute('data-ariza-baslik') || '';
            const mevcutNot = triggerBtn.getAttribute('data-cozum-notu') || '';

            const form = cozumNotuModal.querySelector('#cozumNotuForm');
            const baslikEl = cozumNotuModal.querySelector('#modalArizaBaslik');
            const textareaEl = cozumNotuModal.querySelector('#modalCozumNotu');

            if (form) form.action = editUrl;
            if (baslikEl) baslikEl.textContent = arizaBaslik;
            if (textareaEl) {
                textareaEl.value = mevcutNot;
                setTimeout(function () {
                    textareaEl.focus();
                }, 150);
            }
        });
    }
});
