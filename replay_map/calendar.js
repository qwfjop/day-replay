const calendars = new WeakMap();

export default function renderCalendar({parentElement, data, setTriggerValue}) {
  const input = parentElement.querySelector(".record-calendar input");
  if (!input || !data?.selected) return;
  let state = calendars.get(input);
  if (!state) {
    const flatpickr = globalThis.flatpickr;
    const picker = flatpickr(input, {
      locale: flatpickr.l10ns.ko,
      dateFormat: "Y-m-d",
      ariaDateFormat: "Y년 m월 j일",
      defaultDate: data.selected,
      enable: data.dates,
      minDate: data.dates[0],
      maxDate: data.dates.at(-1),
      disableMobile: true,
      static: true,
      onChange: (_, day) => {
        if (day) setTriggerValue("select", day);
      },
    });
    state = {picker, dates: data.dates.join(",")};
    calendars.set(input, state);
    const removal = new MutationObserver(() => {
      if (input.isConnected) return;
      picker.destroy();
      calendars.delete(input);
      removal.disconnect();
    });
    removal.observe(document.body, {subtree: true, childList: true});
    removal.observe(parentElement, {subtree: true, childList: true});
    return;
  }

  const dates = data.dates.join(",");
  if (state.dates !== dates) {
    state.picker.set({enable: data.dates, minDate: data.dates[0], maxDate: data.dates.at(-1)});
    state.dates = dates;
  }
  if (input.value !== data.selected) state.picker.setDate(data.selected, false, "Y-m-d");
}
