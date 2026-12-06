const token = document.getElementById('reset-token');
if (token && location.hash) {
  token.value = location.hash.slice(1);
  history.replaceState(null, '', location.pathname);
}
for (const field of document.querySelectorAll('input[type=password]')) {
  const wrap = document.createElement('div');
  wrap.className = 'password-wrap';
  field.before(wrap);
  const toggle = document.createElement('button');
  toggle.type = 'button';
  toggle.textContent = 'Show';
  toggle.setAttribute('aria-controls', field.id);
  toggle.addEventListener('click', () => {
    field.type = field.type === 'password' ? 'text' : 'password';
    toggle.textContent = field.type === 'password' ? 'Show' : 'Hide';
  });
  wrap.append(field,toggle);
}
const confirmField = document.getElementById('confirm_password');
if (confirmField) {
  const password = document.getElementById('password');
  const validate = () => confirmField.setCustomValidity(confirmField.value === password.value ? '' : 'Passwords do not match.');
  for (const field of [password,confirmField]) field.addEventListener('input',validate);
}
