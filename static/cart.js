import { fetchProducts, formatPrice, readCart, setCartQuantity } from './store.js';

const cartPage = document.querySelector('#cart');
const items = document.querySelector('#cart-items');
const statusMessage = document.querySelector('#cart-status');
const total = document.querySelector('#cart-total');
const itemTemplate = document.querySelector('#cart-item');
let products;

function updateSummary(cart) {
    total.hidden = !products || cart.size === 0;
    if (cart.size === 0) {
        statusMessage.textContent = 'Your cart is empty.';
    } else if (!products) {
        statusMessage.textContent = 'Could not load current prices. Refresh to try again.';
    } else {
        statusMessage.textContent = Array.from(cart.keys()).some(id => !products.has(id))
            ? 'Unavailable products are excluded from the estimated total.'
            : '';
    }

    if (total.hidden) {
        return;
    }

    let amount = 0n;
    for (const [id, quantity] of cart) {
        const product = products.get(id);
        if (product) {
            amount += BigInt(product.price_uzs) * BigInt(quantity);
        }
    }
    total.textContent = `Estimated total: ${formatPrice(amount)}`;
}

function updateQuantity(input, id) {
    const quantity = input.valueAsNumber;
    if (!Number.isSafeInteger(quantity) || quantity < 1) {
        input.value = input.defaultValue;
        statusMessage.textContent = 'Enter a positive whole-number quantity.';
        return;
    }

    try {
        const cart = setCartQuantity(id, quantity);
        input.defaultValue = String(quantity);
        updateSummary(cart);
    } catch {
        input.value = input.defaultValue;
        statusMessage.textContent = 'Could not save your cart in this browser.';
    }
}

function renderCart(cart) {
    const rows = Array.from(cart, ([id, quantity]) => {
        const row = itemTemplate.content.cloneNode(true);
        const product = products?.get(id);
        const name = product?.name ?? `Product #${id}`;
        row.querySelector('[data-name]').textContent = name;
        row.querySelector('[data-price]').textContent = product
            ? `${formatPrice(product.price_uzs)} each`
            : 'Current price unavailable';

        const input = row.querySelector('[data-quantity]');
        input.defaultValue = String(quantity);
        input.setAttribute('aria-label', `Quantity for ${name}`);
        input.addEventListener('change', () => updateQuantity(input, id));

        const remove = row.querySelector('[data-remove]');
        remove.setAttribute('aria-label', `Remove ${name}`);
        remove.addEventListener('click', () => {
            try {
                renderCart(setCartQuantity(id, 0));
            } catch {
                statusMessage.textContent = 'Could not save your cart in this browser.';
            }
        });
        return row;
    });

    items.replaceChildren(...rows);
    updateSummary(cart);
}

async function loadCart() {
    let cart;
    try {
        cart = readCart();
    } catch {
        statusMessage.textContent = 'Could not open your cart in this browser.';
        return;
    }

    if (cart.size > 0) {
        statusMessage.textContent = 'Loading current prices…';
        try {
            const catalogue = await fetchProducts(cartPage.dataset.productsUrl);
            products = new Map(catalogue.map(product => [product.id, product]));
        } catch {
            products = null;
        }
    }
    renderCart(cart);
}

loadCart();
