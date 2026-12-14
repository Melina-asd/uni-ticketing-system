export const statuses = {
  pending: 'در انتظار بررسی', in_progress: 'در حال بررسی', answered: 'پاسخ‌داده‌شده', closed: 'اتمام کار',
};
export const staffStatuses = { ...statuses, referred: 'ارجاع‌شده' };

export const priorities = { low: 'کم', normal: 'عادی', high: 'زیاد', urgent: 'فوری' };
export const maxAttachmentSize = 5 * 1024 * 1024;
