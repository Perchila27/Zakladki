document.addEventListener('DOMContentLoaded', function() {
    // Добавление тегов при вводе
    const tagInput = document.querySelector('input[name="tags"]');
    if (tagInput) {
        tagInput.addEventListener('keydown', function(e) {
            if (e.key === ',' || e.key === 'Enter') {
                e.preventDefault();
                const value = this.value.trim();
                if (value) {
                    const tag = value.startsWith('#') ? value : '#' + value;
                    const existing = this.value.split(',').map(t => t.trim()).filter(t => t);
                    if (!existing.includes(tag)) {
                        this.value = existing.concat(tag).join(', ');
                    }
                }
            }
        });
    }

    // Фильтрация
    const filterForm = document.getElementById('filter-form');
    if (filterForm) {
        filterForm.addEventListener('submit', function(e) {
            e.preventDefault();
            const formData = new FormData(filterForm);
            const params = new URLSearchParams();
            for (let [key, value] of formData.entries()) {
                if (value) params.append(key, value);
            }
            window.location.search = params.toString();
        });
    }

    // Открытие ссылки в новой вкладке
    document.querySelectorAll('.link-item a[href]').forEach(link => {
        link.addEventListener('click', function(e) {
            if (this.closest('.link-item')) {
                e.preventDefault();
                window.open(this.href, '_blank');
            }
        });
    });

    // Удаление категории/тега
    document.querySelectorAll('.sidebar .delete-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const id = this.dataset.id;
            const type = this.dataset.type;
            if (confirm(`Удалить ${type}?`)) {
                fetch(`/category/delete/${id}`, { method: 'GET' })
                    .then(() => location.reload());
            }
        });
    });
});
