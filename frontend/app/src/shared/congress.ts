const FIRST_YEAR = 1789;
const START_DAY = 3;

/** The Congress sitting on a day; a new one begins on January 3 of each odd year. */
export function currentCongress(day = new Date()): number {
  const year = day.getUTCFullYear();
  const congress = Math.floor((year - FIRST_YEAR) / 2) + 1;
  const notYetSeated = year % 2 === 1 && day.getUTCMonth() === 0 && day.getUTCDate() < START_DAY;
  return notYetSeated ? congress - 1 : congress;
}

/** For sentences, such as "113th Congress (2013)". */
export function congressWithYear(congress: number): string {
  return `${ordinal(congress)} Congress (${FIRST_YEAR + 2 * (congress - 1)})`;
}

function ordinal(value: number): string {
  const suffix = { one: 'st', two: 'nd', few: 'rd', other: 'th', zero: 'th', many: 'th' };
  return `${value}${suffix[new Intl.PluralRules('en', { type: 'ordinal' }).select(value)]}`;
}
