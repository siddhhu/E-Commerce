import { type ClassValue, clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]) {
    return twMerge(clsx(inputs));
}

export function formatPrice(price: number): string {
    const numericPrice = typeof price === 'number' ? price : parseFloat(String(price));
    if (isNaN(numericPrice)) return '₹ 0.00';
    
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
    }).format(numericPrice);
}

export const formatCurrency = formatPrice;

// Old WordPress images are gone (the host answers 404 over https), so never
// request them: each one cost a slow failed request and slowed every page.
const DEAD_IMAGE_HOSTS = ['pranjay.com/wp-content', 'www.pranjay.com/wp-content'];

export function resolveImageUrl(url?: string | null): string {
    if (!url) return '/placeholder.jpg';
    if (DEAD_IMAGE_HOSTS.some((host) => url.includes(host))) return '/placeholder.jpg';
    if (url.startsWith('http') || url.startsWith('data:') || url.startsWith('blob:')) return url;

    if (url.startsWith('/uploads')) {
        const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL?.replace(/\/api\/v1\/?$/, '').replace(/\/$/, '');
        return apiBaseUrl ? `${apiBaseUrl}${url}` : url;
    }

    return url.startsWith('/') ? url : `/${url}`;
}

export function formatDate(date: string | Date): string {
    return new Intl.DateTimeFormat('en-IN', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
    }).format(new Date(date));
}

export function slugify(text: string): string {
    return text
        .toLowerCase()
        .replace(/\s+/g, '-')
        .replace(/[^\w-]+/g, '')
        .replace(/--+/g, '-')
        .replace(/^-+/, '')
        .replace(/-+$/, '');
}

export function getDiscountPercentage(mrp: number, sellingPrice: number): number {
    if (mrp <= 0) return 0;
    return Math.round(((mrp - sellingPrice) / mrp) * 100);
}
