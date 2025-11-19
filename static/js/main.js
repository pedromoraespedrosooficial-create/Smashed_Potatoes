/* ---
   Smashed Potatoes - main.js v2.5 (Slider Removido)
   (Seu JS v2.1 original + Filtro)
--- */

document.addEventListener("DOMContentLoaded", () => {
    
    // --- Lógica do Dropdown de Usuário (Seu código) ---
    const dropdown = document.getElementById('user-dropdown');
    // ... (todo o seu código do dropdown) ...
    if (dropdown) {
        const toggle = dropdown.querySelector('.dropdown-toggle');
        const menu = dropdown.querySelector('.dropdown-menu');

        toggle.addEventListener('click', (e) => {
            e.stopPropagation();
            menu.classList.toggle('active');
        });

        window.addEventListener('click', (e) => {
            if (menu.classList.contains('active') && !dropdown.contains(e.target)) {
                menu.classList.remove('active');
            }
        });
    }

    
    // --- Lógica de Fade-in (Sua versão - Mantida) ---
    const elementsToFade = document.querySelectorAll('.fade-in');
    // ... (todo o seu código do fade-in) ...
    const observerOptions = {
        root: null,
        rootMargin: '0px',
        threshold: 0.1
    };

    const observerCallback = (entries, observer) => {
        entries.forEach((entry, index) => {
            if (entry.isIntersecting) {
                if (entry.target.classList.contains('card')) {
                    const delay = (index % 10) * 100;
                    entry.target.style.transitionDelay = `${delay}ms`;
                }
                entry.target.classList.add('is-visible');
                observer.unobserve(entry.target);
            }
        });
    };

    const observer = new IntersectionObserver(observerCallback, observerOptions);
    elementsToFade.forEach(element => {
        observer.observe(element);
    });

    setTimeout(() => {
        elementsToFade.forEach(element => {
            const rect = element.getBoundingClientRect();
            if (rect.top < window.innerHeight && rect.bottom >= 0) {
                if (!element.classList.contains('card')) {
                    element.classList.add('is-visible');
                    observer.unobserve(element);
                }
            }
        });
    }, 100);

    
    // --- Lógica do Contador de Caracteres (Sua versão - Mantida) ---
    const inputsWithMaxlength = document.querySelectorAll('input[maxlength], textarea[maxlength]');
    // ... (todo o seu código do contador) ...
    inputsWithMaxlength.forEach(input => {
        const wrapper = input.closest('.input-wrapper');
        if (!wrapper) return;
        
        let counter = wrapper.querySelector('.char-counter');
        if (!counter && wrapper.nextElementSibling && wrapper.nextElementSibling.classList.contains('char-counter')) {
            counter = wrapper.nextElementSibling;
        }

        if (!counter) return;

        const maxLen = input.getAttribute('maxlength');
        
        function updateCounter() {
            const currentLen = input.value.length;
            counter.textContent = `${currentLen} / ${maxLen}`;
            counter.classList.toggle('danger', currentLen >= maxLen);
        }

        input.addEventListener('input', updateCounter);
        updateCounter();
    });


    // --- Lógica do Formulário de Resposta (Seu código - Mantido) ---
    const replyFormContainer = document.getElementById('reply-form-container');
    // ... (todo o seu código do formulário de resposta) ...
    const mainCommentSection = document.querySelector('.comment-section');

    if (replyFormContainer && mainCommentSection) {
        
        const replyForm = replyFormContainer.querySelector('form');
        const parentIdInput = replyForm.querySelector('#reply-parent-id');
        const replyTextarea = replyForm.querySelector('#reply-comentario');
        const cancelBtn = replyForm.querySelector('.btn-cancel-reply');

        document.querySelectorAll('.btn-reply').forEach(button => {
            button.addEventListener('click', (e) => {
                e.preventDefault();
                const commentId = e.target.dataset.commentId;
                const targetThread = document.getElementById(`comment-thread-${commentId}`);

                if (targetThread) {
                    parentIdInput.value = commentId;
                    targetThread.appendChild(replyFormContainer);
                    replyFormContainer.style.display = 'block';
                    replyTextarea.focus();
                }
            });
        });

        cancelBtn.addEventListener('click', (e) => {
            e.preventDefault();
            replyTextarea.value = '';
            parentIdInput.value = '';
            replyFormContainer.style.display = 'none';
            mainCommentSection.appendChild(replyFormContainer);
        });
    }

    // --- Lógica do Botão "Voltar ao Topo" (Seu código - Mantido) ---
    const scrollTopBtn = document.getElementById('scrollTopBtn');
    // ... (todo o seu código do botão de topo) ...
    if (scrollTopBtn) {
        window.addEventListener('scroll', () => {
            if (window.scrollY > 300) {
                scrollTopBtn.classList.add('visible');
            } else {
                scrollTopBtn.classList.remove('visible');
            }
        });

        scrollTopBtn.addEventListener('click', (e) => {
            e.preventDefault();
            window.scrollTo({
                top: 0,
                behavior: 'smooth'
            });
        });
    }
    
    // --- Lógica de Sincronização de Avaliação (Seu código - Mantido) ---
    const ratingForm = document.getElementById('rating-form');
    // ... (todo o seu código de sincronia de avaliação) ...
    if (ratingForm) {
        const presetSelect = ratingForm.querySelector('#rating-select-preset');
        const preciseInput = ratingForm.querySelector('#rating-input-precise');

        if (presetSelect && preciseInput) {
            presetSelect.addEventListener('change', () => {
                const selectedValue = presetSelect.value;
                if (selectedValue) {
                    preciseInput.value = selectedValue;
                }
            });
            preciseInput.addEventListener('input', () => {
                presetSelect.value = "";
            });
        }
    }

    // --- (NOVO!) CHAMADA APENAS DO FILTRO ---
    // initTrailerSlider(); // <-- REMOVIDO
    initFilterToggle();

}); // <-- FIM DO "DOMContentLoaded"


// /**
//  * (FUNÇÃO DO SLIDER REMOVIDA)
//  */
// function initTrailerSlider() { ... }


/**
 * (FUNÇÃO DO FILTRO MANTIDA) 7. LÓGICA DO MENU DE FILTRO
 */
function initFilterToggle() {
    const toggleBtn = document.getElementById('filter-toggle-btn');
    const filterMenu = document.getElementById('filter-menu-collapsible');

    if (!toggleBtn || !filterMenu) return;

    toggleBtn.addEventListener('click', () => {
        if (filterMenu.classList.contains('filter-menu-hidden')) {
            filterMenu.classList.remove('filter-menu-hidden');
            filterMenu.classList.add('filter-menu-visible');
            toggleBtn.textContent = 'Filtros (Esconder)';
        } else {
            filterMenu.classList.add('filter-menu-hidden');
            filterMenu.classList.remove('filter-menu-visible');
            toggleBtn.textContent = 'Filtros (Mostrar)';
        }
    });
}