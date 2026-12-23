// Add enter key support
document.addEventListener('DOMContentLoaded', function() {
    const input = document.querySelector('input[name="city"]');
    if (input) {
        input.focus();

        const error = document.querySelector('.error');

        if (error) {
            input.addEventListener('input', function() {
                error.remove();
            }, { once: true });
        }
    }
});