for (const button of document.querySelectorAll('[data-dismiss]')) button.addEventListener('click',()=>button.closest('.toast').remove());
for (const button of document.querySelectorAll('[data-back]')) button.addEventListener('click',()=>history.back());
for (const button of document.querySelectorAll('[data-menu]')) button.addEventListener('click',()=>{const menu=document.querySelector('.sidebar');const open=menu.classList.toggle('is-open');button.setAttribute('aria-expanded',String(open));});
