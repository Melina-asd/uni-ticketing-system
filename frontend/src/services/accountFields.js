export const normalizeDigits = (value) => value.replace(/[۰-۹٠-٩]/g, (digit) => String(digit.charCodeAt(0) & 15));
export const searchKey = (value) => normalizeDigits(value).toLowerCase().replace(/[يى]/g, 'ی').replace(/ك/g, 'ک').replace(/[\s\u200c]+/g, ' ').trim();
export const minimumPasswordLength = 8;
export const shortPasswordMessage = 'رمز عبور باید حداقل ۸ کاراکتر داشته باشد';
