// main.js - Funcionalidades JS para Task Manager 

document.addEventListener('DOMContentLoaded', function() {
  // Delegación para envío de formulario de cita rápida
  document.body.addEventListener('submit', function(e) {
    if (e.target && e.target.matches('form[action^="/citas/nueva"]')) {
      if (e.target.closest('#modalCitaRapida')) {
        e.preventDefault();
        const form = e.target;
        const formData = new FormData(form);
        fetch(form.action + '?modal=1', {
          method: 'POST',
          body: formData
        })
        .then(async res => {
          const contentType = res.headers.get('content-type');
          if (contentType && contentType.includes('application/json')) {
            const data = await res.json();
            if (data.success) {
              // Cerrar modal y recargar calendario
              const modal = bootstrap.Modal.getInstance(document.getElementById('modalCitaRapida'));
              modal.hide();
              if (window.calendar) {
                window.calendar.refetchEvents();
              } else {
                location.reload();
              }
            }
          } else {
            // Si no es JSON, es HTML del formulario con errores
            const html = await res.text();
            document.getElementById('cita-rapida-form-container').innerHTML = html;
          }
        });
      }
    }
  });
}); 