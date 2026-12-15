import { fetchProducts, formatPrice, readCart, setCartQuantity } from './store.js';

const grid = document.querySelector('#product-grid');
const search = document.querySelector('#product-search');
const statusMessage = document.querySelector('#catalogue-status');
const cardTemplate = document.querySelector('#product-card');
const cartFeedback = document.querySelector('#cart-feedback');
const cartError = document.querySelector('#cart-error');

function showCartError(message) {
    cartError.textContent = message;
    cartError.hidden = false;
}

function bindCartControls(card, id, name, quantity) {
    const add = card.querySelector('[data-add]');
    const controls = card.querySelector('[data-cart-controls]');
    const minus = card.querySelector('[data-minus]');
    const plus = card.querySelector('[data-plus]');
    const count = card.querySelector('[data-quantity]');
    minus.setAttribute('aria-label', `Decrease quantity of ${name}`);
    plus.setAttribute('aria-label', `Increase quantity of ${name}`);

    function showQuantity(value) {
        add.hidden = value > 0;
        controls.hidden = value === 0;
        count.textContent = value;
    }

    function changeQuantity(delta) {
        try {
            const next = Math.max(0, (readCart().get(id) ?? 0) + delta);
            if (!Number.isSafeInteger(next)) {
                showCartError('This item has reached the maximum quantity.');
                return;
            }
            setCartQuantity(id, next);
            cartError.hidden = true;
            showQuantity(next);
            if (next === 0) {
                add.focus();
            }
            cartFeedback.textContent = `${name}: ${next} in cart.`;
        } catch {
            showCartError('Could not save your cart in this browser.');
        }
    }

    showQuantity(quantity);
    add.addEventListener('click', () => {
        changeQuantity(1);
        if (add.hidden) {
            plus.focus();
        }
    });
    minus.addEventListener('click', () => changeQuantity(-1));
    plus.addEventListener('click', () => changeQuantity(1));
    return showQuantity;
}

function renderProducts(products) {
    const query = search.value.trim().toLowerCase();
    const matches = products.filter(({ name, category }) =>
        name.toLowerCase().includes(query) || category.toLowerCase().includes(query)
    );

    const cart = readCatalogueCart();
    const controls = new Map();
    const cards = matches.map(({ id, name, category, price_uzs }) => {
        const card = cardTemplate.content.cloneNode(true);
        card.querySelector('[data-name]').textContent = name;
        card.querySelector('[data-category]').textContent = category;
        card.querySelector('[data-price]').textContent = formatPrice(price_uzs);
        controls.set(id, bindCartControls(card, id, name, cart.get(id) ?? 0));
        return card;
    });

    grid.replaceChildren(...cards);
    statusMessage.textContent = matches.length ? '' : 'No products found.';
    statusMessage.hidden = matches.length > 0;
    return controls;
}

function readCatalogueCart() {
    try {
        return readCart();
    } catch {
        showCartError('Could not open your cart in this browser.');
        return new Map();
    }
}

async function loadProducts() {
    try {
        const products = await fetchProducts(grid.dataset.productsUrl);
        let controls = renderProducts(products);
        search.addEventListener('input', () => { controls = renderProducts(products); });
        function refreshQuantities() {
            const cart = readCatalogueCart();
            for (const [id, showQuantity] of controls) {
                showQuantity(cart.get(id) ?? 0);
            }
        }
        window.addEventListener('pageshow', refreshQuantities);
        window.addEventListener('storage', refreshQuantities);
        search.disabled = false;
    } catch {
        statusMessage.className = 'alert alert-danger py-2';
        statusMessage.textContent = 'Could not load products. Please refresh to try again.';
        statusMessage.hidden = false;
    }
}

loadProducts();
