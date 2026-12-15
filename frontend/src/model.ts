/** Build a shared query for analytics, pagination and exports. */
export function query(gene: string, category: string, search: string): string {
  return new URLSearchParams({ gene, category, search }).toString();
}
export type Count = { label: string | number; count: number };
export type Overview = {
  stats: {
    records: number;
    variants: number;
    genes: number;
    uncertain: number;
  };
  options: string[];
  categories: Count[];
  chromosomes: Count[];
  genes: Count[];
  reviews: Count[];
  years: Count[];
  snapshot: {
    source: string;
    retrieved_at: string;
    sha256: string;
    genes: string;
  };
};
export type Variant = {
  variation_id: string;
  gene: string;
  chromosome: string;
  position: number | null;
  category: string;
  significance: string;
  conditions: string;
  review: string;
  name: string;
  evaluated: string | null;
};
