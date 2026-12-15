import { fetchProducts, formatPrice, readCart, removeOrderedItems, setCartQuantity } from './store.js';

const cartPage = document.querySelector('#cart');
const items = document.querySelector('#cart-items');
const statusMessage = document.querySelector('#cart-status');
const total = document.querySelector('#cart-total');
const itemTemplate = document.querySelector('#cart-item');
const placeOrder = document.querySelector('#place-order');
const checkoutStatus = document.querySelector('#checkout-status');
let products;
let submitting = false;

function updateSummary(cart) {
    if (placeOrder) {
        placeOrder.disabled = submitting || cart.size === 0;
    }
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

async function checkout() {
    if (submitting) {
        return;
    }
    submitting = true;
    placeOrder.disabled = true;
    checkoutStatus.textContent = 'Placing demo order…';
    let cart;
    try {
        cart = readCart();
        const response = await fetch(placeOrder.dataset.url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRF-Token': placeOrder.dataset.csrf
            },
            body: JSON.stringify({
                items: Array.from(cart, ([product_id, quantity]) => ({ product_id, quantity }))
            })
        });
        const result = await response.json().catch(() => null);
        if (response.status !== 201) {
            throw new Error(result?.error || 'Could not place the demo order.');
        }
        if (!Number.isInteger(result?.id)) {
            throw new Error('Could not confirm the order. Check your order history before trying again.');
        }
    } catch (error) {
        checkoutStatus.textContent = error instanceof TypeError
            ? 'Could not confirm the order. Check your order history before trying again.'
            : error.message;
        submitting = false;
        placeOrder.disabled = !cart?.size;
        return;
    }

    try {
        removeOrderedItems(cart);
    } catch {
        checkoutStatus.textContent = 'Order saved, but this browser could not clear the cart. See Orders.';
        return;
    }
    location.assign(placeOrder.dataset.historyUrl);
}

placeOrder?.addEventListener('click', checkout);

loadCart();
