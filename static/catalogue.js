import { fetchProducts, formatPrice, readCart, setCartQuantity } from './store.js';

const grid = document.querySelector('#product-grid');
const search = document.querySelector('#product-search');
const statusMessage = document.querySelector('#catalogue-status');
const cardTemplate = document.querySelector('#product-card');
const cartFeedback = document.querySelector('#cart-feedback');

function renderProducts(products) {
    const query = search.value.trim().toLowerCase();
    const matches = products.filter(({ name, category }) =>
        name.toLowerCase().includes(query) || category.toLowerCase().includes(query)
    );

    const cards = matches.map(({ id, name, category, price_uzs }) => {
        const card = cardTemplate.content.cloneNode(true);
        card.querySelector('[data-name]').textContent = name;
        card.querySelector('[data-category]').textContent = category;
        card.querySelector('[data-price]').textContent = formatPrice(price_uzs);
        card.querySelector('[data-add]').addEventListener('click', () => {
            try {
                const quantity = (readCart().get(id) ?? 0) + 1;
                if (!Number.isSafeInteger(quantity)) {
                    cartFeedback.textContent = 'This item has reached the maximum quantity.';
                    return;
                }
                setCartQuantity(id, quantity);
                cartFeedback.textContent = `${name} added to cart (${quantity}).`;
            } catch {
                cartFeedback.textContent = 'Could not save your cart in this browser.';
            }
        });
        return card;
    });

    grid.replaceChildren(...cards);
    statusMessage.textContent = matches.length ? '' : 'No products found.';
    statusMessage.hidden = matches.length > 0;
}

async function loadProducts() {
    try {
        const products = await fetchProducts(grid.dataset.productsUrl);
        renderProducts(products);
        search.addEventListener('input', () => renderProducts(products));
        search.disabled = false;
    } catch {
        statusMessage.className = 'alert alert-danger py-2';
        statusMessage.textContent = 'Could not load products. Please refresh to try again.';
        statusMessage.hidden = false;
    }
}

loadProducts();
