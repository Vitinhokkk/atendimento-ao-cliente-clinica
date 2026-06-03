document.addEventListener('DOMContentLoaded', () => {
    const now = new Date();
    const hour = now.getHours();
    const greeting = hour < 12 ? 'Bom dia' : hour < 18 ? 'Boa tarde' : 'Boa noite';

    document.querySelectorAll('[data-greeting]').forEach((el) => {
        el.textContent = greeting;
    });

    const cards = document.querySelectorAll('.panel, .stat-card, .mini-profile-card, .quick-action-card, .connection-banner');
    cards.forEach((card, index) => {
        card.classList.add('animate-in');
        card.style.animationDelay = `${index * 60}ms`;
    });

    const chips = document.querySelectorAll('.role-chip');
    chips.forEach((chip) => {
        chip.addEventListener('mouseenter', () => chip.classList.add('active'));
        chip.addEventListener('mouseleave', () => chip.classList.remove('active'));
    });
});
