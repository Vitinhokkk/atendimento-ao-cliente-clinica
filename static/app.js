document.addEventListener('DOMContentLoaded', () => {
    const dateInput = document.getElementById('appointment_date');
    const timeSelect = document.getElementById('appointment_time');

    if (dateInput) {
        const today = new Date().toISOString().split('T')[0];
        dateInput.setAttribute('min', today);
    }

    if (!dateInput || !timeSelect) return;

    const updateSlots = async () => {
        const date = dateInput.value;
        timeSelect.innerHTML = '<option value="">Carregando horários...</option>';

        if (!date) {
            timeSelect.innerHTML = '<option value="">Selecione a data primeiro</option>';
            return;
        }

        const selectedDate = new Date(date);
        const today = new Date();
        today.setHours(0, 0, 0, 0);

        if (selectedDate < today) {
            timeSelect.innerHTML = '<option value="">Data deve ser futura</option>';
            return;
        }

        try {
            const response = await fetch(`/api/slots?date=${encodeURIComponent(date)}`);
            const data = await response.json();

            if (data.available && data.available.length > 0) {
                timeSelect.innerHTML = '<option value="">Selecione um horário</option>';
                data.available.forEach(slot => {
                    const option = document.createElement('option');
                    option.value = slot;
                    option.textContent = slot;
                    timeSelect.appendChild(option);
                });
            } else {
                timeSelect.innerHTML = '<option value="">Nenhum horário disponível</option>';
            }
        } catch (error) {
            console.error('Erro ao carregar horários:', error);
            timeSelect.innerHTML = '<option value="">Erro ao carregar horários</option>';
        }
    };

    dateInput.addEventListener('change', updateSlots);
});
