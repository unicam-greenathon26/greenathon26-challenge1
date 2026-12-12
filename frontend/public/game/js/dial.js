// The façade shows time in Camerino even when the viewer is abroad.
// Query the timezone once per minute and step the hands once per second.
// The caller supplies the scene's pause behavior, with no background timer.
export function clockwork(church) {
  const hour = church.getObjectByName('Ore');
  const minute = church.getObjectByName('Minuti');
  if (!hour || !minute) return;
  const local = new Intl.DateTimeFormat('it-IT', {
    timeZone: 'Europe/Rome', hourCycle: 'h23', hour: '2-digit', minute: '2-digit',
  });
  let last, period, minutes;
  return function setTime(now = Date.now()) {
    const second = Math.floor(now / 1000);
    if (second === last) return;
    last = second;
    const current = Math.floor(second / 60);
    if (period !== current) {
      const parts = local.formatToParts(now);
      const value = type => Number(parts.find(p => p.type === type).value);
      minutes = (value('hour') % 12) * 60 + value('minute');
      period = current;
    }
    const elapsed = (second - 60 * current) / 60;
    hour.rotation.z = -Math.PI * 2 * ((minutes + elapsed) / 720);
    minute.rotation.z = -Math.PI * 2 * ((minutes % 60 + elapsed) / 60);
  };
}
