document.addEventListener('alpine:init', () => {
  Alpine.data('periodSelector', (defaultDays) => ({
    activeDays: defaultDays,
    fp: null,

    init() {
      this.fp = flatpickr(this.$refs.datepicker, {
        mode: 'range',
        dateFormat: 'd/m/Y',
        locale: 'pt',
        disableMobile: true,
        onClose: (dates) => {
          if (dates.length === 2) {
            this.activeDays = null;
            this.dispatch(null, dates[0], dates[1]);
          }
        },
      });
      this.dispatch(this.activeDays);
    },

    setDays(days) {
      this.activeDays = days;
      this.fp.clear();
      this.dispatch(days);
    },

    dispatch(days, dateFrom = null, dateTo = null) {
      const detail = days
        ? { days: parseInt(days) }
        : {
            date_from: this.formatDate(dateFrom),
            date_to: this.formatDate(dateTo),
          };
      document.dispatchEvent(new CustomEvent('orion:period-change', { detail }));
    },

    formatDate(d) {
      return d.toISOString().split('T')[0];
    },
  }));
});