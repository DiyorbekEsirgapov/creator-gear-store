const adminProducts = document.querySelector('#admin-products');

async function changeProduct(container, url, method, data) {
    const error = container.querySelector('[role="alert"]');
    const buttons = container.querySelectorAll('button');
    error.hidden = true;
    buttons.forEach(button => { button.disabled = true; });
    try {
        const response = await fetch(url, {
            method,
            headers: {
                'Content-Type': 'application/json',
                'X-CSRF-Token': adminProducts.dataset.csrf
            },
            body: data ? JSON.stringify(data) : undefined
        });
        if (response.ok) {
            location.reload();
            return;
        }
        const body = await response.json().catch(() => ({}));
        error.textContent = body.error || 'Could not save the change. Refresh and try again.';
    } catch {
        error.textContent = 'Could not reach the store. Try again.';
    }
    error.hidden = false;
    buttons.forEach(button => { button.disabled = false; });
}

function toggleNewCategory(form) {
    const creating = form.elements.category.value === 'new';
    form.querySelector('[data-new-category]').hidden = !creating;
    form.elements.new_category.disabled = !creating;
    form.elements.new_category.required = creating;
}

adminProducts.addEventListener('change', event => {
    if (event.target.matches('select[name="category"]')) {
        toggleNewCategory(event.target.form);
    }
});

adminProducts.addEventListener('submit', event => {
    event.preventDefault();
    const form = event.target;
    const selection = form.elements.category.value;
    changeProduct(form, form.dataset.productUrl, form.dataset.method, {
        name: form.elements.name.value,
        category: selection === 'new' ? form.elements.new_category.value : selection.slice('saved:'.length),
        price_uzs: form.elements.price_uzs.valueAsNumber
    });
});

adminProducts.addEventListener('click', event => {
    const button = event.target;
    const row = button.closest('[data-product-row]');
    if (!row) {
        return;
    }
    const summary = row.querySelector('[data-product-summary]');
    const editor = row.querySelector('[data-product-editor]');
    if (button.matches('[data-edit]')) {
        summary.hidden = true;
        editor.hidden = false;
        editor.querySelector('input').focus();
    } else if (button.matches('[data-cancel]')) {
        const form = button.form;
        form.reset();
        toggleNewCategory(form);
        form.querySelector('[role="alert"]').hidden = true;
        editor.hidden = true;
        summary.hidden = false;
        summary.querySelector('[data-edit]').focus();
    } else if (button.matches('[data-delete]') && window.confirm('Delete this product?')) {
        changeProduct(summary, button.dataset.productUrl, 'DELETE');
    }
});
