document.addEventListener('DOMContentLoaded', function () {
    // Giriş ekranındaki demo hesap butonlarıyla tek tıkla form doldurma
    const demoButtons = document.querySelectorAll('[data-demo-user]');
    const usernameInput = document.getElementById('id_username');
    const passwordInput = document.getElementById('id_password');

    if (demoButtons.length && usernameInput && passwordInput) {
        demoButtons.forEach(function (btn) {
            btn.addEventListener('click', function () {
                usernameInput.value = btn.getAttribute('data-demo-user') || '';
                passwordInput.value = btn.getAttribute('data-demo-pass') || '';
                usernameInput.focus();
            });
        });
    }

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
});
