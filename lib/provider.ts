/** A provider supplies prices in USD and whole-company market capitalization in USD.
 * Daily prices must be split-adjusted (not dividend-adjusted) for price returns.
 * Dates are US trading-session dates, YYYY-MM-DD. Values are null if unavailable. */
export type Quote = { ticker:string; price:number|null; marketCap:number|null; returns: Partial<Record<Period, number|null>>; updatedAt:string|null };
export type Period = '1D'|'5D'|'10D'|'20D'|'60D'|'120D'|'250D'|'YTD';
export type DailyPoint = { date:string; close:number|null; marketCap:number|null };
export type Benchmark = {symbol:'NDX'|'SOX'; returns:Partial<Record<Period,number|null>>; updatedAt:string|null};
export interface MarketDataProvider {
  getQuotes(tickers:string[]):Promise<Quote[]>;
  getHistory(ticker:string):Promise<DailyPoint[]>;
  getBenchmarks():Promise<Benchmark[]>;
}
/** Default provider has no external requests or fabricated market values. */
export const emptyProvider: MarketDataProvider = {async getQuotes(){return []},async getHistory(){return []},async getBenchmarks(){return []}};
