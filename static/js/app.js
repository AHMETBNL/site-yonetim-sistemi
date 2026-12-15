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
        let kayitliPlakalar = {};
        const plakaJsonEl = document.getElementById('kayitli-plakalar-data');
        if (plakaJsonEl && plakaJsonEl.textContent) {
            try {
                kayitliPlakalar = JSON.parse(plakaJsonEl.textContent);
            } catch (_) {
                kayitliPlakalar = {};
            }
        }

        const daireSelect = document.getElementById('id_daire');
        const adSoyadInput = document.getElementById('id_ad_soyad');
        const sakinBilgiBox = document.getElementById('plaka-sakin-bilgi');
        const sakinBilgiMetin = document.getElementById('plaka-sakin-bilgi-metin');

        function checkRegisteredPlate() {
            const deger = plakaInput.value.trim().toUpperCase();
            const eslesen = kayitliPlakalar[deger];
            if (eslesen && (!girisTipiSelect || girisTipiSelect.value === 'arac')) {
                if (daireSelect && eslesen.daire_id) {
                    daireSelect.value = String(eslesen.daire_id);
                }
                if (adSoyadInput && !adSoyadInput.value.trim() && eslesen.sakin_ad_soyad) {
                    adSoyadInput.value = eslesen.sakin_ad_soyad;
                }
                if (sakinBilgiBox && sakinBilgiMetin) {
                    const aracEk = eslesen.arac_bilgisi ? ' (' + eslesen.arac_bilgisi + ')' : '';
                    sakinBilgiMetin.textContent =
                        'Kayıtlı Site Sakini Aracı (#' + eslesen.plaka_id + ') — ' +
                        eslesen.sakin_ad_soyad + ' • ' + eslesen.daire_baslik + aracEk;
                    sakinBilgiBox.classList.remove('d-none');
                }
            } else if (sakinBilgiBox) {
                sakinBilgiBox.classList.add('d-none');
            }
        }

        plakaInput.addEventListener('input', function () {
            this.value = this.value.toUpperCase();
            checkRegisteredPlate();
        });
        if (girisTipiSelect) {
            girisTipiSelect.addEventListener('change', checkRegisteredPlate);
        }
        checkRegisteredPlate();
    }

    const yeniPlakaInput = document.getElementById('id_yeni_plaka');
    if (yeniPlakaInput) {
        yeniPlakaInput.addEventListener('input', function () {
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
