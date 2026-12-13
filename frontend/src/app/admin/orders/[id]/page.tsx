'use client';

import { use, useEffect, useState } from 'react';
import { adminApi, Order } from '@/lib/api';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { ArrowLeft, Package, Truck, CreditCard, User as UserIcon, XCircle } from 'lucide-react';
import { useToast } from '@/hooks/use-toast';
import { formatCurrency, formatDate } from '@/lib/utils';
import Link from 'next/link';

export default function AdminOrderDetailPage({ params }: { params: Promise<{ id: string }> }) {
    const { id } = use(params);
    const [order, setOrder] = useState<Order | null>(null);
    const [isLoading, setIsLoading] = useState(true);
    const [cancellingItemId, setCancellingItemId] = useState<string | null>(null);
    const { toast } = useToast();

    const fetchOrder = async () => {
        setIsLoading(true);
        try {
            const data = await adminApi.getOrder(id);
            setOrder(data);
        } catch (error: any) {
             toast({
                title: "Error fetching order",
                description: error.message || "Failed to load order details",
                variant: "destructive"
            });
        } finally {
            setIsLoading(false);
        }
    };

    useEffect(() => {
        fetchOrder();
    }, [id]);

    const handleStatusChange = async (newStatus: string) => {
        try {
            await adminApi.updateOrderStatus(id, newStatus);
            toast({ title: "Order status updated successfully" });
            fetchOrder(); // refresh data
        } catch (error: any) {
            toast({
                title: "Failed to update status",
                description: error.message || "Ensure you have the right permissions.",
                variant: "destructive"
            });
        }
    };

    const canCancelItems = !['shipped', 'delivered', 'cancelled'].includes(order?.status || '');

    const handleCancelItem = async (itemId: string, productName: string) => {
        const reason = window.prompt(
            `Reason for cancelling "${productName}"?`,
            'Item unavailable with admin/seller'
        );
        if (reason === null) return;

        setCancellingItemId(itemId);
        try {
            const updatedOrder = await adminApi.cancelOrderItem(id, itemId, reason.trim() || 'Item unavailable');
            setOrder(updatedOrder);
            toast({
                title: 'Product cancelled from order',
                description: 'Totals were recalculated, invoice regeneration started, and customer email was queued.',
            });
        } catch (error: any) {
            toast({
                title: 'Failed to cancel product',
                description: error.message || 'Please try again.',
                variant: 'destructive'
            });
        } finally {
            setCancellingItemId(null);
        }
    };

    if (isLoading) return <div className="p-8 text-center text-slate-500">Loading order details...</div>;
    if (!order) return <div className="p-8 text-center text-slate-500">Order not found.</div>;

    return (
        <div className="space-y-6 max-w-5xl mx-auto">
            <div className="flex items-center gap-4">
                <Link href="/admin/orders">
                    <Button variant="outline" size="sm" className="gap-2">
                        <ArrowLeft className="h-4 w-4" /> Back to Orders
                    </Button>
                </Link>
                <div>
                    <h1 className="text-2xl font-bold tracking-tight text-slate-900">
                        Order #{order.order_number}
                    </h1>
                    <p className="text-slate-500 text-sm">{formatDate(order.created_at)}</p>
                </div>
            </div>

            <div className="grid gap-6 md:grid-cols-3">
                {/* Left Column - Main Details */}
                <div className="md:col-span-2 space-y-6">
                    {/* Items */}
                    <Card>
                        <CardHeader>
                            <CardTitle className="text-lg flex items-center gap-2">
                                <Package className="h-5 w-5 text-slate-500" />
                                Order Items
                            </CardTitle>
                        </CardHeader>
                        <CardContent>
                            <div className="space-y-4">
                                {order.items?.map((item, index) => (
                                    <div key={item.id || index} className={`flex justify-between gap-4 items-start border-b pb-4 last:border-0 last:pb-0 ${item.is_cancelled ? 'opacity-70' : ''}`}>
                                        <div className="min-w-0">
                                            <div className="flex flex-wrap items-center gap-2">
                                                <p className={`font-medium ${item.is_cancelled ? 'text-slate-500 line-through' : 'text-slate-900'}`}>
                                                    {item.product_name}
                                                </p>
                                                {item.is_cancelled && (
                                                    <span className="rounded-full bg-red-50 px-2 py-0.5 text-xs font-semibold text-red-700">
                                                        Cancelled
                                                    </span>
                                                )}
                                            </div>
                                            <p className="text-sm text-slate-500">HSN Code: {item.product_sku}</p>
                                            <p className="text-sm text-slate-600 mt-1">
                                                Qty: {item.quantity} × {formatCurrency(item.unit_price)}
                                            </p>
                                            {item.cancellation_reason && (
                                                <p className="mt-1 text-xs text-red-600">
                                                    Reason: {item.cancellation_reason}
                                                </p>
                                            )}
                                        </div>
                                        <div className="flex shrink-0 flex-col items-end gap-2">
                                            <p className={`font-medium ${item.is_cancelled ? 'text-slate-400 line-through' : ''}`}>
                                                {formatCurrency(item.total_price)}
                                            </p>
                                            {canCancelItems && !item.is_cancelled && (
                                                <Button
                                                    type="button"
                                                    variant="outline"
                                                    size="sm"
                                                    className="h-8 gap-1 border-red-200 text-red-700 hover:bg-red-50 hover:text-red-800"
                                                    disabled={cancellingItemId === item.id}
                                                    onClick={() => handleCancelItem(item.id, item.product_name)}
                                                >
                                                    <XCircle className="h-3.5 w-3.5" />
                                                    {cancellingItemId === item.id ? 'Cancelling...' : 'Cancel item'}
                                                </Button>
                                            )}
                                        </div>
                                    </div>
                                ))}
                            </div>
                            {canCancelItems && (
                                <p className="mt-4 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-800">
                                    Use item cancellation only when a product cannot be fulfilled. The order total and invoice will be revised automatically.
                                </p>
                            )}
                        </CardContent>
                        <div className="bg-slate-50 p-6 border-t mt-4">
                            <div className="space-y-2 text-sm">
                                <div className="flex justify-between">
                                    <span className="text-slate-500">Subtotal</span>
                                    <span>{formatCurrency(order.subtotal)}</span>
                                </div>
                                {order.discount_amount > 0 && (
                                    <div className="flex justify-between text-green-600">
                                        <span>Discount</span>
                                        <span>-{formatCurrency(order.discount_amount)}</span>
                                    </div>
                                )}
                                <div className="flex justify-between">
                                    <span className="text-slate-500">Delivery Fee</span>
                                    <span>{order.shipping_amount === 0 ? 'Free' : formatCurrency(order.shipping_amount)}</span>
                                </div>
                                <div className="flex justify-between">
                                    <span className="text-slate-500">Tax</span>
                                    <span>{formatCurrency(order.tax_amount)}</span>
                                </div>
                                <div className="pt-2 mt-2 border-t flex justify-between font-bold text-lg">
                                    <span>Total</span>
                                    <span>{formatCurrency(order.total_amount)}</span>
                                </div>
                            </div>
                        </div>
                    </Card>
                </div>

                {/* Right Column - Status & Info */}
                <div className="space-y-6">
                    {/* Admin Actions */}
                    <Card className="border-primary/20 shadow-sm">
                        <CardHeader className="pb-3">
                            <CardTitle className="text-lg">Update Status</CardTitle>
                        </CardHeader>
                        <CardContent>
                            <div className="space-y-3">
                                <div>
                                    <label className="text-xs font-medium text-slate-500 mb-1 block">Fulfillment Status</label>
                                    <select
                                        value={order.status}
                                        onChange={(e) => handleStatusChange(e.target.value)}
                                        className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-primary"
                                    >
                                        <option value="pending">Pending</option>
                                        <option value="confirmed">Confirmed</option>
                                        <option value="processing">Processing</option>
                                        <option value="shipped">Shipped</option>
                                        <option value="delivered">Delivered</option>
                                        <option value="cancelled">Cancelled</option>
                                    </select>
                                </div>
                            </div>
                        </CardContent>
                    </Card>

                    {/* Customer & Shipping */}
                    <Card>
                        <CardHeader className="pb-3">
                            <CardTitle className="text-lg flex items-center gap-2">
                                <UserIcon className="h-5 w-5 text-slate-500" />
                                Customer Details
                            </CardTitle>
                        </CardHeader>
                        <CardContent className="text-sm space-y-4">
                            <div>
                                <p className="font-medium text-slate-900">{order.customer_name || 'Guest User'}</p>
                                <p className="text-slate-600">{order.customer_email || 'No email provided'}</p>
                                {order.customer_phone && <p className="text-slate-600">{order.customer_phone}</p>}
                            </div>
                        </CardContent>
                    </Card>

                    <Card>
                        <CardHeader className="pb-3">
                            <CardTitle className="text-lg flex items-center gap-2">
                                <Truck className="h-5 w-5 text-slate-500" />
                                Delivery Details
                            </CardTitle>
                        </CardHeader>
                        <CardContent className="text-sm space-y-4">
                            <div>
                                <p className="font-medium text-slate-900 mb-2">Delivery Address</p>
                                {order.shipping_address_data ? (
                                    <div className="text-slate-600 space-y-1">
                                        <p className="font-medium">{order.shipping_address_data.full_name}</p>
                                        <p>{order.shipping_address_data.address_line1}</p>
                                        {order.shipping_address_data.address_line2 && <p>{order.shipping_address_data.address_line2}</p>}
                                        <p>{order.shipping_address_data.city}, {order.shipping_address_data.state} {order.shipping_address_data.postal_code}</p>
                                        <p>{order.shipping_address_data.country}</p>
                                        <p className="mt-2 text-slate-500 flex items-center gap-2">
                                            Phone: {order.shipping_address_data.phone}
                                        </p>
                                    </div>
                                ) : (
                                    <p className="text-slate-500 italic">No delivery address recorded for this order.</p>
                                )}
                            </div>
                            <div className="pt-4 border-t">
                                <p className="font-medium mb-1 text-slate-500">Delivery Method</p>
                                <p className="text-slate-900">Standard Delivery</p>
                            </div>
                        </CardContent>
                    </Card>

                    {/* Payment Info */}
                    <Card>
                        <CardHeader className="pb-3">
                            <CardTitle className="text-lg flex items-center gap-2">
                                <CreditCard className="h-5 w-5 text-slate-500" />
                                Payment details
                            </CardTitle>
                        </CardHeader>
                        <CardContent className="text-sm space-y-4">
                            {order.promo_code && (
                                <div>
                                    <p className="text-slate-500 mb-1">Promo Code</p>
                                    <p className="font-mono font-medium">{order.promo_code}</p>
                                </div>
                            )}

                            {order.order_metadata?.refund_due_amount && (
                                <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
                                    <p className="font-semibold text-amber-900">Refund/adjustment due</p>
                                    <p className="mt-1 text-amber-800">
                                        {formatCurrency(Number(order.order_metadata.refund_due_amount))}
                                    </p>
                                    {order.order_metadata.refund_reason && (
                                        <p className="mt-1 text-xs text-amber-700">
                                            {order.order_metadata.refund_reason}
                                        </p>
                                    )}
                                </div>
                            )}

                            {order.invoice_url && (
                                <div className="pt-2 border-t">
                                    <a
                                        href={order.invoice_url}
                                        target="_blank"
                                        rel="noreferrer"
                                    >
                                        <Button variant="outline" className="w-full gap-2 font-semibold">
                                            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/></svg>
                                            Download Tax Invoice
                                        </Button>
                                    </a>
                                </div>
                            )}
                            <div>
                                <p className="text-slate-500 mb-1">Method</p>
                                <p className="font-medium">
                                    {order.payment_method === 'cod' ? 'Cash on Delivery (COD)' : 'Online Payment'}
                                </p>
                            </div>
                            <div>
                                <p className="text-slate-500 mb-1">Status</p>
                                <span className={`px-2 py-1 text-xs font-semibold rounded-full ${
                                    order.payment_status === 'paid' ? 'bg-green-100 text-green-800' : 'bg-amber-100 text-amber-800'
                                }`}>
                                    {order.payment_status.toUpperCase()}
                                </span>
                            </div>
                        </CardContent>
                    </Card>
                </div>
            </div>
        </div>
    );
}
