// Sayfa içi işlem sonrası dikey kaydırma konumunu (scrollY) koruma
(function () {
    const scrollKey = 'scroll_pos:' + window.location.pathname;

    function saveScrollPosition() {
        try {
            sessionStorage.setItem(scrollKey, String(window.scrollY || window.pageYOffset || 0));
        } catch (_) {}
    }

    function restoreScrollPosition(clearAfter) {
        try {
            const raw = sessionStorage.getItem(scrollKey);
            if (raw === null) return;
            const targetY = parseInt(raw, 10);
            if (!Number.isNaN(targetY) && targetY >= 0) {
                window.scrollTo(0, targetY);
            }
            if (clearAfter) {
                sessionStorage.removeItem(scrollKey);
            }
        } catch (_) {}
    }

    document.addEventListener('DOMContentLoaded', function () {
        restoreScrollPosition(false);
    });

    window.addEventListener('load', function () {
        restoreScrollPosition(true);
    });

    document.addEventListener(
        'submit',
        function () {
            saveScrollPosition();
        },
        true
    );

    document.addEventListener(
        'click',
        function (event) {
            const actionEl = event.target.closest(
                'table a[href], .mobile-record-card a[href], .app-card a[href^="?"], [data-preserve-scroll]'
            );
            if (!actionEl) return;
            const href = actionEl.getAttribute('href') || '';
            if (href && !href.startsWith('#') && !href.startsWith('javascript:')) {
                saveScrollPosition();
            }
        },
        true
    );
})();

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

    // Şifre alanları için göz ikonu (Göster / Gizle) — event delegation (sayfa & modal uyumlu)
    document.addEventListener('click', function (event) {
        const btn = event.target.closest('[data-toggle-password]');
        if (!btn) return;
        event.preventDefault();

        const targetSelector = btn.getAttribute('data-toggle-password');
        let input = targetSelector ? document.querySelector(targetSelector) : null;
        if (!input) {
            const wrap = btn.closest('.password-input-wrap');
            if (wrap) input = wrap.querySelector('input');
        }
        if (!input) return;

        const gizliMi = input.getAttribute('type') === 'password' || input.type === 'password';
        input.setAttribute('type', gizliMi ? 'text' : 'password');
        input.type = gizliMi ? 'text' : 'password';
        input.style.webkitTextSecurity = 'none';
        btn.setAttribute('aria-pressed', gizliMi ? 'true' : 'false');

        const icon = btn.querySelector('i');
        if (icon) {
            icon.className = gizliMi ? 'bi bi-eye-slash' : 'bi bi-eye';
        }
    });

    // Site Sakini / Kullanıcı oluşturma formunda canlı şifre doğrulama
    const kullaniciForm = document.getElementById('kullanici-olustur-form');
    const pwInput = document.getElementById('id_password');
    const pwConfirmInput = document.getElementById('id_password_confirm');
    const rulesBox = document.getElementById('password-rules-box');
    const clientErrWrap = document.getElementById('password-client-error');

    if (kullaniciForm && pwInput && pwConfirmInput && rulesBox) {
        const ruleEls = {
            length: rulesBox.querySelector('[data-rule="length"]'),
            letter: rulesBox.querySelector('[data-rule="letter"]'),
            number: rulesBox.querySelector('[data-rule="number"]'),
            match: rulesBox.querySelector('[data-rule="match"]'),
        };

        function evaluatePasswordRules() {
            const pw = pwInput.value || '';
            const pw2 = pwConfirmInput.value || '';
            const checks = {
                length: pw.length >= 8,
                letter: /[A-Za-zÇĞİÖŞÜçğıöşü]/.test(pw),
                number: /\d/.test(pw),
                match: pw.length > 0 && pw === pw2,
            };

            Object.keys(checks).forEach(function (key) {
                const el = ruleEls[key];
                if (!el) return;
                const ok = checks[key];
                el.classList.toggle('is-valid', ok);
                const icon = el.querySelector('i');
                if (icon) {
                    icon.className = ok ? 'bi bi-check-circle-fill' : 'bi bi-circle';
                }
            });

            if (checks.length && checks.letter && checks.number && checks.match && clientErrWrap) {
                clientErrWrap.classList.add('d-none');
            }
            return checks;
        }

        pwInput.addEventListener('input', evaluatePasswordRules);
        pwConfirmInput.addEventListener('input', evaluatePasswordRules);
        evaluatePasswordRules();

        kullaniciForm.addEventListener('submit', function (event) {
            const checks = evaluatePasswordRules();
            const ok = checks.length && checks.letter && checks.number && checks.match;
            if (!ok) {
                event.preventDefault();
                let mesaj = 'Lütfen şifre kurallarının tamamını sağlayın (en az 8 karakter, harf ve rakam).';
                if (checks.length && checks.letter && checks.number && !checks.match) {
                    mesaj = 'Şifre ve Şifre Tekrar alanları birbiriyle eşleşmiyor.';
                    pwConfirmInput.classList.add('is-invalid');
                    pwConfirmInput.focus();
                } else {
                    pwInput.classList.add('is-invalid');
                    pwInput.focus();
                }
                if (clientErrWrap) {
                    const alertBox = clientErrWrap.querySelector('.alert');
                    if (alertBox) alertBox.textContent = mesaj;
                    clientErrWrap.classList.remove('d-none');
                }
            }
        });
    }

    // Sakin Plakalarını Yönet Bootstrap Modal (Yönetici & Güvenlik ortak — canlı yükleme + AJAX CRUD)
    const plakaModal = document.getElementById('plakaYonetModal');
    if (plakaModal) {
        let sakinPlakalariMap = {};
        const sakinPlakaJsonEl = document.getElementById('sakin-plakalari-data');
        if (sakinPlakaJsonEl) {
            try {
                sakinPlakalariMap = JSON.parse(sakinPlakaJsonEl.textContent || '{}');
            } catch (_) {
                sakinPlakalariMap = {};
            }
        }

        const csrfToken = plakaModal.getAttribute('data-csrf') || '';
        const nextQuery = plakaModal.getAttribute('data-next-query') || '';
        const titleEl = document.getElementById('plakaYonetModalLabel');
        const subtitleEl = document.getElementById('plakaYonetModalSubtitle');
        const feedbackEl = document.getElementById('plakaYonetFeedback');
        const listEl = document.getElementById('plakaYonetList');
        const ekleForm = document.getElementById('plakaYonetEkleForm');
        const sakinIdInput = document.getElementById('plakaYonetSakinId');

        let aktifSakinId = '';
        let modalDirty = false;

        function showModalFeedback(message, isError) {
            if (!feedbackEl) return;
            if (!message) {
                feedbackEl.className = 'd-none mb-2';
                feedbackEl.textContent = '';
                return;
            }
            feedbackEl.className =
                'alert ' + (isError ? 'alert-danger' : 'alert-success') + ' py-2 px-3 small mb-2';
            feedbackEl.textContent = message;
        }

        async function postPlakaAjax(url, formData) {
            const resp = await fetch(url, {
                method: 'POST',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'X-CSRFToken': csrfToken,
                    Accept: 'application/json',
                },
                body: formData,
            });
            let json = {};
            try {
                json = await resp.json();
            } catch (_) {
                json = {};
            }
            if (!resp.ok || !json.ok) {
                throw new Error(json.error || 'İşlem sırasında bir hata oluştu.');
            }
            return json;
        }

        function renderPlakaModal(sakinBilgi, focusPlakaId) {
            if (!sakinBilgi || !listEl) return;
            aktifSakinId = String(sakinBilgi.sakin_id);
            sakinPlakalariMap[aktifSakinId] = sakinBilgi;

            if (titleEl) titleEl.textContent = 'Plakaları Yönet — ' + sakinBilgi.ad_soyad;
            if (subtitleEl) {
                subtitleEl.textContent =
                    sakinBilgi.daire + ' • ' + sakinBilgi.plakalar.length + ' kayıtlı plaka';
            }
            if (ekleForm && sakinBilgi.ekle_url) {
                ekleForm.action = sakinBilgi.ekle_url;
                const plakaAddInput = ekleForm.querySelector('input[name="plaka"]');
                const aracAddInput = ekleForm.querySelector('input[name="arac_bilgisi"]');
                if (plakaAddInput) {
                    plakaAddInput.value = '';
                    plakaAddInput.oninput = function () {
                        this.value = this.value.toUpperCase();
                    };
                }
                if (aracAddInput) aracAddInput.value = '';
            }
            if (sakinIdInput) sakinIdInput.value = aktifSakinId;

            listEl.innerHTML = '';

            if (!sakinBilgi.plakalar.length) {
                const bos = document.createElement('p');
                bos.className = 'text-muted small mb-0';
                bos.textContent = 'Bu site sakinine henüz araç plakası tanımlanmamış.';
                listEl.appendChild(bos);
                return;
            }

            sakinBilgi.plakalar.forEach(function (item) {
                const kart = document.createElement('div');
                kart.className = 'border rounded-3 p-2 px-3 bg-light bg-opacity-50';

                const viewRow = document.createElement('div');
                viewRow.className = 'd-flex flex-wrap justify-content-between align-items-center gap-2';

                const infoCol = document.createElement('div');
                const pill = document.createElement('span');
                pill.className = 'plate-pill small';
                pill.textContent = '#' + item.id + ' • ' + item.plaka;
                infoCol.appendChild(pill);

                if (item.arac_bilgisi) {
                    const aracEl = document.createElement('div');
                    aracEl.className = 'small text-muted mt-1';
                    aracEl.textContent = item.arac_bilgisi;
                    infoCol.appendChild(aracEl);
                }

                const actionCol = document.createElement('div');
                actionCol.className = 'd-flex gap-1';

                const editBtn = document.createElement('button');
                editBtn.type = 'button';
                editBtn.className = 'btn btn-outline-dark btn-sm';
                editBtn.innerHTML = '<i class="bi bi-pencil"></i> Düzenle';

                const delBtn = document.createElement('button');
                delBtn.type = 'button';
                delBtn.className = 'btn btn-outline-danger btn-sm';
                delBtn.innerHTML = '<i class="bi bi-trash"></i> Sil';
                delBtn.addEventListener('click', async function () {
                    if (!window.confirm(item.plaka + ' plaka kaydını silmek istediğinize emin misiniz?')) {
                        return;
                    }
                    delBtn.disabled = true;
                    try {
                        const fd = new FormData();
                        fd.append('csrfmiddlewaretoken', csrfToken);
                        if (nextQuery) fd.append('next_query', nextQuery);
                        const res = await postPlakaAjax(item.delete_url, fd);
                        modalDirty = true;
                        showModalFeedback(res.message || 'Plaka silindi.', false);
                        renderPlakaModal(res.data, '');
                    } catch (err) {
                        delBtn.disabled = false;
                        showModalFeedback(err.message, true);
                    }
                });

                actionCol.appendChild(editBtn);
                actionCol.appendChild(delBtn);
                viewRow.appendChild(infoCol);
                viewRow.appendChild(actionCol);
                kart.appendChild(viewRow);

                // Satır içi düzenleme formu
                const editForm = document.createElement('form');
                editForm.method = 'post';
                editForm.action = item.update_url;
                editForm.className = 'row g-2 mt-2 pt-2 border-top d-none';

                const colPlaka = document.createElement('div');
                colPlaka.className = 'col-12 col-sm-5';
                const inPlaka = document.createElement('input');
                inPlaka.type = 'text';
                inPlaka.name = 'plaka';
                inPlaka.value = item.plaka;
                inPlaka.required = true;
                inPlaka.className = 'form-control form-control-sm text-uppercase';
                inPlaka.placeholder = 'Plaka';
                inPlaka.addEventListener('input', function () {
                    this.value = this.value.toUpperCase();
                });
                colPlaka.appendChild(inPlaka);

                const colArac = document.createElement('div');
                colArac.className = 'col-12 col-sm-7';
                const inArac = document.createElement('input');
                inArac.type = 'text';
                inArac.name = 'arac_bilgisi';
                inArac.value = item.arac_bilgisi || '';
                inArac.className = 'form-control form-control-sm';
                inArac.placeholder = 'Araç Marka / Model (Opsiyonel)';
                colArac.appendChild(inArac);

                const colBtns = document.createElement('div');
                colBtns.className = 'col-12 d-flex justify-content-end gap-2';

                const cancelBtn = document.createElement('button');
                cancelBtn.type = 'button';
                cancelBtn.className = 'btn btn-outline-secondary btn-sm';
                cancelBtn.textContent = 'İptal';
                cancelBtn.addEventListener('click', function () {
                    editForm.classList.add('d-none');
                });

                const saveBtn = document.createElement('button');
                saveBtn.type = 'submit';
                saveBtn.className = 'btn btn-emerald btn-sm';
                saveBtn.style.minHeight = '31px';
                saveBtn.textContent = 'Kaydet';

                colBtns.appendChild(cancelBtn);
                colBtns.appendChild(saveBtn);
                editForm.appendChild(colPlaka);
                editForm.appendChild(colArac);
                editForm.appendChild(colBtns);

                editForm.addEventListener('submit', async function (e) {
                    e.preventDefault();
                    saveBtn.disabled = true;
                    try {
                        const fd = new FormData();
                        fd.append('csrfmiddlewaretoken', csrfToken);
                        fd.append('plaka', inPlaka.value.trim().toUpperCase());
                        fd.append('arac_bilgisi', inArac.value.trim());
                        if (nextQuery) fd.append('next_query', nextQuery);
                        const res = await postPlakaAjax(item.update_url, fd);
                        modalDirty = true;
                        showModalFeedback(res.message || 'Plaka güncellendi.', false);
                        renderPlakaModal(res.data, '');
                    } catch (err) {
                        saveBtn.disabled = false;
                        showModalFeedback(err.message, true);
                    }
                });

                kart.appendChild(editForm);

                editBtn.addEventListener('click', function () {
                    editForm.classList.toggle('d-none');
                    if (!editForm.classList.contains('d-none')) {
                        inPlaka.focus();
                    }
                });

                if (focusPlakaId && String(item.id) === String(focusPlakaId)) {
                    editForm.classList.remove('d-none');
                }

                listEl.appendChild(kart);
            });
        }

        if (ekleForm) {
            ekleForm.addEventListener('submit', async function (e) {
                e.preventDefault();
                const submitBtn = ekleForm.querySelector('button[type="submit"]');
                const plakaField = ekleForm.querySelector('input[name="plaka"]');
                const aracField = ekleForm.querySelector('input[name="arac_bilgisi"]');
                if (!plakaField || !plakaField.value.trim()) {
                    showModalFeedback('Plaka bilgisi zorunludur.', true);
                    return;
                }
                if (submitBtn) submitBtn.disabled = true;
                try {
                    const fd = new FormData(ekleForm);
                    fd.set('plaka', plakaField.value.trim().toUpperCase());
                    fd.set('arac_bilgisi', aracField ? aracField.value.trim() : '');
                    const res = await postPlakaAjax(ekleForm.action, fd);
                    modalDirty = true;
                    showModalFeedback(res.message || 'Plaka eklendi.', false);
                    renderPlakaModal(res.data, '');
                } catch (err) {
                    showModalFeedback(err.message, true);
                } finally {
                    if (submitBtn) submitBtn.disabled = false;
                }
            });
        }

        plakaModal.addEventListener('show.bs.modal', async function (event) {
            const trigger = event.relatedTarget;
            if (!trigger) return;
            modalDirty = false;
            showModalFeedback('', false);

            const sakinId = trigger.getAttribute('data-sakin-id') || '';
            const focusPlakaId = trigger.getAttribute('data-focus-plaka-id') || '';
            const fetchUrl =
                trigger.getAttribute('data-fetch-url') ||
                (sakinPlakalariMap[sakinId] ? sakinPlakalariMap[sakinId].fetch_url : '');

            if (sakinPlakalariMap[sakinId]) {
                renderPlakaModal(sakinPlakalariMap[sakinId], focusPlakaId);
            } else if (listEl) {
                listEl.innerHTML = '<div class="small text-muted">Plakalar yükleniyor...</div>';
            }

            if (fetchUrl) {
                try {
                    const resp = await fetch(fetchUrl, {
                        headers: { Accept: 'application/json', 'X-Requested-With': 'XMLHttpRequest' },
                    });
                    if (resp.ok) {
                        const freshData = await resp.json();
                        renderPlakaModal(freshData, focusPlakaId);
                    }
                } catch (_) {
                    // Önbellekten yüklenen mevcut veriler korunur.
                }
            }
        });

        plakaModal.addEventListener('hidden.bs.modal', function () {
            if (modalDirty) {
                window.location.reload();
            }
        });
    }

    // Site Sakini Silme Onay Modalı bağlayıcısı
    const sakinSilModal = document.getElementById('sakinSilModal');
    if (sakinSilModal) {
        sakinSilModal.addEventListener('show.bs.modal', function (event) {
            const trigger = event.relatedTarget;
            if (!trigger) return;
            const deleteUrl = trigger.getAttribute('data-delete-url') || '';
            const sakinAd = trigger.getAttribute('data-sakin-ad') || '';
            const form = document.getElementById('sakinSilForm');
            const adEl = document.getElementById('sakinSilModalAd');
            if (form) form.action = deleteUrl;
            if (adEl) adEl.textContent = sakinAd;
        });
    }

    // Çözülen Arıza Silme Onay Modalı bağlayıcısı
    const arizaSilModal = document.getElementById('arizaSilModal');
    if (arizaSilModal) {
        arizaSilModal.addEventListener('show.bs.modal', function (event) {
            const trigger = event.relatedTarget;
            if (!trigger) return;
            const deleteUrl = trigger.getAttribute('data-delete-url') || '';
            const arizaBaslik = trigger.getAttribute('data-ariza-baslik') || '';
            const form = document.getElementById('arizaSilForm');
            const baslikEl = document.getElementById('arizaSilModalBaslik');
            if (form) form.action = deleteUrl;
            if (baslikEl) baslikEl.textContent = arizaBaslik;
        });
    }

    // Açık / Koyu Tema geçişi (localStorage kalıcı)
    function syncThemeIcons() {
        const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
        document.querySelectorAll('[data-theme-icon]').forEach(function (iconEl) {
            const extraSize = iconEl.classList.contains('fs-5') ? ' fs-5' : '';
            iconEl.className = (isDark ? 'bi bi-sun-fill' : 'bi bi-moon-stars-fill') + extraSize;
        });
    }

    syncThemeIcons();

    document.addEventListener('click', function (event) {
        const toggleBtn = event.target.closest('[data-theme-toggle]');
        if (!toggleBtn) return;
        const current = document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
        const next = current === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', next);
        document.documentElement.setAttribute('data-bs-theme', next);
        try {
            localStorage.setItem('site_yonetim_theme', next);
        } catch (_) {}
        syncThemeIcons();
        document.dispatchEvent(new CustomEvent('site-theme-change', { detail: { theme: next } }));
    });

    // Tek Tıkla Demo Girişi butonları — yalnızca alanları doldurur, otomatik göndermez
    document.addEventListener('click', function (event) {
        const demoBtn = event.target.closest('[data-demo-username]');
        if (!demoBtn) return;
        const username = demoBtn.getAttribute('data-demo-username') || '';
        const password = demoBtn.getAttribute('data-demo-password') || '';
        const userInput = document.getElementById('id_username');
        const passInput = document.getElementById('id_password');
        if (userInput) {
            userInput.value = username;
            userInput.dispatchEvent(new Event('input', { bubbles: true }));
        }
        if (passInput) {
            passInput.value = password;
            passInput.dispatchEvent(new Event('input', { bubbles: true }));
        }
        const submitBtn = document.querySelector('#login-form button[type="submit"]');
        if (submitBtn) {
            submitBtn.focus();
        }
    });
});
