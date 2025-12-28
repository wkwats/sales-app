"use client";

import { useEffect, useMemo, useState, useCallback } from "react";
import { useCompanyStore } from "@/lib/store/companyStore";
import { useRouter } from "next/navigation";

type Item = {
  qbo_item_id: string;
  sku: string | null;
  name: string;
  type: string;
  unit_price: number;
  qty_on_hand: number | null;
  active: boolean;
};

type CartLine = {
  qbo_item_id: string;
  name: string;
  unit_price: number;
  qty: number;
};

type Sale = {
  sale_id: string;
  status: string;
  total: number;
  qbo_salesreceipt_id: string | null;
  doc_number: string | null;
  location_id: string;
  created_at: string | null;
};

type Customer = {
  qbo_customer_id: string;
  display_name: string;
  company_name: string | null;
  email: string | null;
  phone: string | null;
  active: boolean;
  balance: number | null;
};

const LS_KEYS = {
  locationId: "pos.locationId",
  docNumber: "pos.docNumber",
  customerName: "pos.customerName",
} as const;

export default function POSPage() {
  const router = useRouter();
  const { companyId, clearCompanyId } = useCompanyStore();
  const [locationId, setLocationId] = useState("default");
  const [customerName, setCustomerName] = useState("");

  const [items, setItems] = useState<Item[]>([]);
  const [loadingItems, setLoadingItems] = useState(false);
  const [itemsError, setItemsError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [itemTypeFilter, setItemTypeFilter] = useState<string>("all");
  const [syncingCatalog, setSyncingCatalog] = useState(false);

  const [cart, setCart] = useState<CartLine[]>([]);
  const [docNumber, setDocNumber] = useState("POS-0001");

  const [checkoutLoading, setCheckoutLoading] = useState(false);
  const [checkoutResult, setCheckoutResult] = useState<any>(null);
  const [checkoutError, setCheckoutError] = useState<string | null>(null);
  
  // Payment state
  const [showPaymentModal, setShowPaymentModal] = useState(false);
  const [selectedPaymentMethod, setSelectedPaymentMethod] = useState<string | null>(null);
  const [paymentId, setPaymentId] = useState<string | null>(null);
  const [paymentStatus, setPaymentStatus] = useState<string | null>(null);
  const [paymentData, setPaymentData] = useState<any>(null);
  const [pollingPayment, setPollingPayment] = useState(false);
  const [paymentReference, setPaymentReference] = useState<string>("");

  const [recentSales, setRecentSales] = useState<Sale[]>([]);
  const [loadingSales, setLoadingSales] = useState(false);
  const [showSalesHistory, setShowSalesHistory] = useState(false);

  const [qboStatus, setQboStatus] = useState<{ connected: boolean; realm_id?: string; expires_at?: string } | null>(null);
  const [checkingConnection, setCheckingConnection] = useState(false);
  const [showQboModal, setShowQboModal] = useState(false);
  const [qboDetails, setQboDetails] = useState<any>(null);

  // Customer management
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [loadingCustomers, setLoadingCustomers] = useState(false);
  const [customerSearch, setCustomerSearch] = useState("");
  const [selectedCustomerId, setSelectedCustomerId] = useState<string | null>(null);
  const [showCustomerModal, setShowCustomerModal] = useState(false);
  const [syncingCustomers, setSyncingCustomers] = useState(false);

  // QBO Payment Methods (for accounting categorization)
  const [qboPaymentMethods, setQboPaymentMethods] = useState<Array<{id: string; name: string; active: boolean; type: string}>>([]);
  const [loadingPaymentMethods, setLoadingPaymentMethods] = useState(false);
  const [selectedQboPaymentMethodId, setSelectedQboPaymentMethodId] = useState<string | null>(null);

  // Redirect if no company ID
  useEffect(() => {
    if (!companyId) {
      router.push("/");
    }
  }, [companyId, router]);

  // Load persisted defaults
  useEffect(() => {
    try {
      const lid = localStorage.getItem(LS_KEYS.locationId);
      const dn = localStorage.getItem(LS_KEYS.docNumber);
      const cn = localStorage.getItem(LS_KEYS.customerName);
      if (lid) setLocationId(lid);
      if (dn) setDocNumber(dn);
      if (cn) setCustomerName(cn);
    } catch {}
  }, []);

  // Persist settings
  useEffect(() => {
    try {
      localStorage.setItem(LS_KEYS.locationId, locationId);
      localStorage.setItem(LS_KEYS.docNumber, docNumber);
      localStorage.setItem(LS_KEYS.customerName, customerName);
    } catch {}
  }, [locationId, docNumber, customerName]);

  // Check QBO connection status
  async function checkQboStatus() {
    if (!companyId) return;
    setCheckingConnection(true);
    try {
      const r = await fetch("/api/debug/qbo-tokens", {
        headers: { "X-Company-Id": companyId },
      });
      if (r.ok) {
        const data = await r.json();
        setQboStatus({
          connected: !!data.realm_id,
          realm_id: data.realm_id,
          expires_at: data.expires_at,
        });
        setQboDetails(data);
      } else {
        setQboStatus({ connected: false });
        setQboDetails(null);
      }
    } catch {
      setQboStatus({ connected: false });
      setQboDetails(null);
    } finally {
      setCheckingConnection(false);
    }
  }

  useEffect(() => {
    if (companyId) {
      checkQboStatus();
      loadQboPaymentMethods();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [companyId]);

  async function loadQboPaymentMethods() {
    if (!companyId) return;
    setLoadingPaymentMethods(true);
    try {
      const r = await fetch("/api/payment-methods", {
        headers: { "X-Company-Id": companyId },
        cache: "no-store",
      });
      if (r.ok) {
        const data = await r.json();
        console.log("Loaded QBO payment methods:", data);
        setQboPaymentMethods(data);
      } else {
        const errorText = await r.text();
        console.warn("Failed to load QBO payment methods:", r.status, errorText);
        // If QBO is not connected or endpoint fails, payment methods will be empty
        setQboPaymentMethods([]);
      }
    } catch (e) {
      console.error("Failed to load QBO payment methods:", e);
      setQboPaymentMethods([]);
    } finally {
      setLoadingPaymentMethods(false);
    }
  }

  async function connectToQbo() {
    if (!companyId) return;
    try {
      const r = await fetch("/api/qbo/connect", {
        headers: { "X-Company-Id": companyId },
      });
      if (!r.ok) throw new Error(await r.text());
      const data = await r.json();
      // Redirect to QBO OAuth
      window.location.href = data.auth_url;
    } catch (e: any) {
      alert(`Failed to initiate QBO connection: ${e?.message ?? "Unknown error"}`);
    }
  }

  async function testConnection() {
    if (!companyId) return;
    setCheckingConnection(true);
    try {
      // Try to sync QBO data as a connection test
      const r = await fetch("/api/qbo/sync", {
        method: "POST",
        headers: { "X-Company-Id": companyId },
      });
      if (r.ok) {
        const data = await r.json();
        const itemsCount = data.results?.items?.upserted || 0;
        const customersCount = data.results?.customers?.upserted || 0;
        const paymentMethodsCount = data.results?.payment_methods?.upserted || 0;
        alert(`✅ Connection successful! Synced ${itemsCount} items, ${customersCount} customers, and ${paymentMethodsCount} payment methods from QBO.`);
        await checkQboStatus();
        await Promise.all([loadItems(), loadCustomers(), loadQboPaymentMethods()]);
      } else {
        const text = await r.text();
        throw new Error(text);
      }
    } catch (e: any) {
      alert(`❌ Connection test failed: ${e?.message ?? "Unknown error"}\n\nMake sure you're connected to QBO sandbox first.`);
    } finally {
      setCheckingConnection(false);
    }
  }

  async function loadItems() {
    if (!companyId) return;
    setLoadingItems(true);
    setItemsError(null);
    try {
      const r = await fetch(`/api/items?limit=200`, {
        cache: "no-store",
        headers: { "X-Company-Id": companyId },
      });
      if (!r.ok) throw new Error(await r.text());
      const data = (await r.json()) as Item[];
      setItems(data.filter((x) => x.active));
    } catch (e: any) {
      setItemsError(e?.message ?? "Failed to load items");
    } finally {
      setLoadingItems(false);
    }
  }

  async function syncQbo() {
    if (!companyId) return;
    setSyncingCatalog(true);
    try {
      const r = await fetch("/api/qbo/sync", {
        method: "POST",
        headers: { "X-Company-Id": companyId },
      });
      if (!r.ok) throw new Error(await r.text());
      const data = await r.json();
      
      // Reload all synced data
      await Promise.all([
        loadItems(),
        loadCustomers(),
        loadQboPaymentMethods(),
      ]);
      
      const itemsCount = data.results?.items?.upserted || 0;
      const customersCount = data.results?.customers?.upserted || 0;
      const paymentMethodsCount = data.results?.payment_methods?.upserted || 0;
      
      let message = `✅ QBO Sync Complete!\n\n`;
      message += `• Items: ${itemsCount} updated\n`;
      message += `• Customers: ${customersCount} updated\n`;
      message += `• Payment Methods: ${paymentMethodsCount} updated`;
      
      if (data.errors && data.errors.length > 0) {
        message += `\n\n⚠️ Some syncs had errors:\n${data.errors.join('\n')}`;
      }
      
      alert(message);
    } catch (e: any) {
      alert(`❌ Sync failed: ${e?.message ?? "Unknown error"}`);
    } finally {
      setSyncingCatalog(false);
    }
  }

  async function clearCachedItems() {
    if (!companyId) return;
    if (!confirm("⚠️ Clear all cached items for this company?\n\nThis will delete local inventory cache. QBO will remain the source of truth.\n\nYou can re-sync items after clearing.")) {
      return;
    }
    try {
      const r = await fetch("/api/catalog/clear", {
        method: "DELETE",
        headers: { "X-Company-Id": companyId },
      });
      if (!r.ok) throw new Error(await r.text());
      const data = await r.json();
      await loadItems(); // Reload (will be empty now)
        alert(`✅ Cleared ${data.deleted || 0} cached items.\n\nQBO is now the source of truth. Run "Sync QBO" to repopulate.`);
    } catch (e: any) {
      alert(`Clear failed: ${e?.message ?? "Unknown error"}`);
    }
  }

  async function loadRecentSales() {
    if (!companyId) return;
    setLoadingSales(true);
    try {
      const params = new URLSearchParams({ limit: "20" });
      if (locationId) {
        params.set("location_id", locationId);
      }
      const r = await fetch(`/api/sales?${params}`, {
        headers: { "X-Company-Id": companyId },
      });
      if (r.ok) {
        const data = await r.json();
        setRecentSales(data);
      }
    } catch {
      // Ignore errors
    } finally {
      setLoadingSales(false);
    }
  }

  async function loadCustomers() {
    if (!companyId) return;
    setLoadingCustomers(true);
    try {
      const params = new URLSearchParams({ limit: "100" });
      if (customerSearch.trim()) {
        params.set("search", customerSearch.trim());
      }
      const r = await fetch(`/api/customers?${params}`, {
        headers: { "X-Company-Id": companyId },
      });
      if (r.ok) {
        const data = await r.json();
        setCustomers(data);
      }
    } catch (e: any) {
      console.error("Failed to load customers:", e);
    } finally {
      setLoadingCustomers(false);
    }
  }

  async function syncCustomers() {
    if (!companyId) return;
    setSyncingCustomers(true);
    try {
      const r = await fetch("/api/customers/sync", {
        method: "POST",
        headers: { "X-Company-Id": companyId },
      });
      if (!r.ok) throw new Error(await r.text());
      const data = await r.json();
      await loadCustomers();
      alert(`Customers synced! ${data.upserted || 0} customers updated.`);
    } catch (e: any) {
      alert(`Sync failed: ${e?.message ?? "Unknown error"}`);
    } finally {
      setSyncingCustomers(false);
    }
  }

  useEffect(() => {
    if (companyId) {
      loadItems();
      loadRecentSales();
      loadCustomers();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [companyId, locationId]);

  // Load customers when search changes (debounced)
  useEffect(() => {
    if (!companyId) return;
    const timer = setTimeout(() => {
      loadCustomers();
    }, 300);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [customerSearch, companyId]);

  const selectedCustomer = useMemo(() => {
    if (!selectedCustomerId) return null;
    return customers.find((c) => c.qbo_customer_id === selectedCustomerId);
  }, [customers, selectedCustomerId]);

  // Update customer name when selection changes
  useEffect(() => {
    if (selectedCustomer) {
      setCustomerName(selectedCustomer.display_name);
    }
  }, [selectedCustomer]);

  // Close customer modal when clicking outside (handled by modal backdrop)

  // Filtered items
  const filteredItems = useMemo(() => {
    let filtered = items;
    
    // Search filter
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase();
      filtered = filtered.filter(
        (it) =>
          it.name.toLowerCase().includes(query) ||
          it.sku?.toLowerCase().includes(query) ||
          it.qbo_item_id.includes(query)
      );
    }
    
    // Type filter
    if (itemTypeFilter !== "all") {
      filtered = filtered.filter((it) => it.type === itemTypeFilter);
    }
    
    return filtered;
  }, [items, searchQuery, itemTypeFilter]);

  // Unique item types
  const itemTypes = useMemo(() => {
    const types = new Set(items.map((it) => it.type).filter(Boolean));
    return Array.from(types).sort();
  }, [items]);

  function addToCart(it: Item) {
    setCart((prev) => {
      const idx = prev.findIndex((x) => x.qbo_item_id === it.qbo_item_id);
      if (idx >= 0) {
        const next = [...prev];
        next[idx] = { ...next[idx], qty: next[idx].qty + 1 };
        return next;
      }
      return [
        ...prev,
        {
          qbo_item_id: it.qbo_item_id,
          name: it.name,
          unit_price: it.unit_price ?? 0,
          qty: 1,
        },
      ];
    });
  }

  function removeFromCart(qbo_item_id: string) {
    setCart((prev) => prev.filter((x) => x.qbo_item_id !== qbo_item_id));
  }

  function updateQty(qbo_item_id: string, qty: number) {
    const safeQty = Number.isFinite(qty) ? qty : 0;
    setCart((prev) =>
      prev
        .map((x) => (x.qbo_item_id === qbo_item_id ? { ...x, qty: safeQty } : x))
        .filter((x) => x.qty > 0)
    );
  }

  function clearCart() {
    setCart([]);
  }

  const total = useMemo(
    () => cart.reduce((s, ln) => s + ln.qty * (ln.unit_price ?? 0), 0),
    [cart]
  );

  const itemCount = useMemo(() => cart.reduce((s, ln) => s + ln.qty, 0), [cart]);

  async function checkout() {
    if (!companyId) return;
    if (cart.length === 0) return;
    
    // Show payment method selection modal
    setShowPaymentModal(true);
    setCheckoutError(null);
    setCheckoutResult(null);
  }

  async function initiatePayment(method: string) {
    if (!companyId) return;
    setCheckoutLoading(true);
    setCheckoutError(null);
    setSelectedPaymentMethod(method);

    try {
      const total = cart.reduce((s, ln) => s + ln.qty * (ln.unit_price ?? 0), 0);
      
      // Get customer phone if available
      const selectedCustomer = customers.find((c) => c.qbo_customer_id === selectedCustomerId);
      const customerPhone = selectedCustomer?.phone || null;
      
      // Validate phone for M-PESA methods
      if (method === "MPESA_STK" && !customerPhone) {
        throw new Error("Customer phone number is required for M-PESA STK payments");
      }

      // Validate QBO payment method selection and reference
      if (method === "QBO_MANUAL") {
        if (!selectedQboPaymentMethodId) {
          throw new Error("Please select a QBO payment method");
        }
        // Get selected payment method name to check if it's Cash
        const selectedMethodName = qboPaymentMethods.find(pm => pm.id === selectedQboPaymentMethodId)?.name || "";
        const isCash = selectedMethodName.toLowerCase() === "cash";
        
        // Cash defaults to REF-CASH, others require manual entry
        if (!isCash && (!paymentReference || paymentReference.trim() === "")) {
          throw new Error("Payment reference number is required for this payment method");
        }
        
        // Set default for Cash if not already set
        if (isCash && (!paymentReference || paymentReference.trim() === "")) {
          setPaymentReference("REF-CASH");
          // Wait a moment for state to update, then proceed
          setTimeout(() => {
            initiatePayment("QBO_MANUAL");
          }, 100);
          return;
        }
      }

      const payload: any = {
        amount: total,
        currency: "KES",
        external_ref: docNumber || `POS-${Date.now()}`,
        method: method,
        customer_phone: customerPhone,
        location_id: locationId,
      };

      // Add QBO payment method ID if it's a QBO method
      if (method === "QBO_MANUAL" && selectedQboPaymentMethodId) {
        payload.qbo_payment_method_id = selectedQboPaymentMethodId;
      }

      const r = await fetch("/api/payments", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Company-Id": companyId,
        },
        body: JSON.stringify(payload),
      });

      const text = await r.text();
      if (!r.ok) throw new Error(text);

      const data = JSON.parse(text);
      setPaymentId(data.payment_id);
      setPaymentStatus(data.status);
      setPaymentData(data);
      
      // For PUSH methods, start polling
      if (data.flow_type === "PUSH") {
        setPollingPayment(true);
        // Start polling immediately
        pollPaymentStatus(data.payment_id);
      }
      
      // For QBO_MANUAL methods, auto-confirm and create sale since reference is already provided
      if (method === "QBO_MANUAL" && data.flow_type === "MANUAL") {
        // Auto-confirm the payment immediately since we have the reference
        try {
          // Determine final payment reference
          let finalRef = paymentReference;
          if (!finalRef || finalRef.trim() === "") {
            const selectedPM = qboPaymentMethods.find(pm => pm.id === selectedQboPaymentMethodId);
            if (selectedPM?.name.toLowerCase() === "cash") {
              finalRef = "REF-CASH";
            } else {
              // This shouldn't happen since we validate before initiating
              throw new Error("Payment reference is required");
            }
          }
          
          const confirmPayload = {
            confirmed_by: "pos-system",
            confirmed_note: `Payment reference: ${finalRef}`,
            receipt_no: finalRef,
          };
          
          const confirmR = await fetch(`/api/payments/${data.payment_id}/confirm`, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "X-Company-Id": companyId,
            },
            body: JSON.stringify(confirmPayload),
          });
          
          if (confirmR.ok) {
            const confirmData = await confirmR.json();
            setPaymentStatus(confirmData.status);
            setPaymentData(confirmData);
            
            // Now create the sale
            await createSaleAfterPayment(data.payment_id);
          } else {
            // If payment is already confirmed, just proceed to create sale
            const errorText = await confirmR.text();
            let errorJson;
            try {
              errorJson = JSON.parse(errorText);
            } catch {
              errorJson = { detail: errorText };
            }
            
            if (errorJson.detail && errorJson.detail.includes("already confirmed")) {
              // Payment is already confirmed, fetch current status and proceed
              const statusR = await fetch(`/api/payments/${data.payment_id}`, {
                headers: { "X-Company-Id": companyId },
              });
              if (statusR.ok) {
                const statusData = await statusR.json();
                setPaymentStatus(statusData.status);
                setPaymentData(statusData);
                // Proceed to create sale
                await createSaleAfterPayment(data.payment_id);
              } else {
                throw new Error("Failed to get payment status");
              }
            } else {
              throw new Error(errorJson.detail || "Failed to confirm payment");
            }
          }
        } catch (confirmError: any) {
          console.error("Auto-confirm error:", confirmError);
          setCheckoutError(confirmError?.message ?? "Failed to confirm payment automatically");
          setCheckoutLoading(false);
        }
      }
      
      // For other MANUAL methods, show instructions
      // Modal will handle displaying instructions
      
    } catch (e: any) {
      setCheckoutError(e?.message ?? "Payment initiation failed");
      setCheckoutLoading(false);
    }
  }

  async function pollPaymentStatus(paymentId: string) {
    if (!companyId) return;
    
    // Poll immediately first time
    const checkStatus = async (): Promise<boolean> => {
      try {
        const r = await fetch(`/api/payments/${paymentId}`, {
          headers: {
            "X-Company-Id": companyId,
          },
        });
        
        if (!r.ok) {
          return false;
        }
        
        const data = await r.json();
        setPaymentStatus(data.status);
        setPaymentData(data);
        
        if (data.status === "CONFIRMED") {
          setPollingPayment(false);
          // Payment confirmed, now create sale
          await createSaleAfterPayment(paymentId);
          return false; // Stop polling
        } else if (data.status === "FAILED" || data.status === "CANCELLED" || data.status === "EXPIRED") {
          setPollingPayment(false);
          setCheckoutError(`Payment ${data.status.toLowerCase()}`);
          return false; // Stop polling
        }
        return true; // Continue polling
      } catch (e: any) {
        console.error("Payment polling error:", e);
        return true; // Continue polling on error
      }
    };
    
    // Check immediately
    const shouldContinueImmediate = await checkStatus();
    if (!shouldContinueImmediate) {
      return; // Payment completed or failed immediately
    }
    
    // Then poll every 2 seconds
    const pollInterval = setInterval(async () => {
      const shouldContinue = await checkStatus();
      if (!shouldContinue) {
        clearInterval(pollInterval);
      }
    }, 2000);
    
    // Stop polling after 5 minutes
    const timeoutId = setTimeout(() => {
      clearInterval(pollInterval);
      setPollingPayment(false);
      if (paymentStatus === "PENDING") {
        setCheckoutError("Payment polling timed out. Please check payment status manually.");
      }
    }, 5 * 60 * 1000);
    
    // Store cleanup function
    return () => {
      clearInterval(pollInterval);
      clearTimeout(timeoutId);
    };
  }

  async function createSaleAfterPayment(paymentId: string) {
    if (!companyId || !paymentId) return;
    
    try {
      // For M-PESA STK, get reference from callback (provider_receipt_no)
      // For QBO methods, use manually entered payment reference
      let finalPaymentReference = paymentReference || null;
      
      if (selectedPaymentMethod === "MPESA_STK" && paymentData) {
        // Extract receipt number from M-PESA callback
        const receiptNo = paymentData.provider_receipt_no || paymentData.mpesa_receipt_number || null;
        if (receiptNo) {
          finalPaymentReference = receiptNo;
        }
      } else if (selectedPaymentMethod === "QBO_MANUAL") {
        // QBO methods must have a manually entered reference
        finalPaymentReference = paymentReference || null;
      }
      
      const payload = {
        location_id: locationId,
        doc_number: docNumber || null,
        customer_name: customerName || null,
        payment_reference: finalPaymentReference,
        qbo_payment_method_id: selectedQboPaymentMethodId || null,
        lines: cart.map((ln) => ({
          qbo_item_id: ln.qbo_item_id,
          qty: ln.qty,
          unit_price: ln.unit_price,
        })),
      };

      const r = await fetch("/api/sales", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Company-Id": companyId,
        },
        body: JSON.stringify(payload),
      });

      const text = await r.text();
      if (!r.ok) throw new Error(text);

      const data = JSON.parse(text);
      setCheckoutResult(data);
      
      // Reset POS for next transaction
      setShowPaymentModal(false);
      clearCart();
      setDocNumber(bumpDoc(docNumber));
      setCustomerName("");
      setSelectedCustomerId(null);
      setPaymentId(null);
      setPaymentStatus(null);
      setPaymentData(null);
      setPaymentReference("");
      setSelectedQboPaymentMethodId(null);
      setSelectedPaymentMethod(null);
      setPollingPayment(false);
      setCheckoutError(null);
      setCheckoutLoading(false);
      
      // Reload recent sales for this location
      loadRecentSales();
    } catch (e: any) {
      setCheckoutError(e?.message ?? "Failed to create sale after payment");
    } finally {
      setCheckoutLoading(false);
    }
  }

  async function confirmManualPayment() {
    if (!paymentId || !companyId) return;
    
    setCheckoutLoading(true);
    try {
      const r = await fetch(`/api/payments/${paymentId}/confirm`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Company-Id": companyId,
        },
        body: JSON.stringify({
          confirmed_by: "cashier", // In production, use actual user ID
          confirmed_note: "Payment confirmed manually",
        }),
      });

      if (!r.ok) {
        const text = await r.text();
        throw new Error(text);
      }

      const data = await r.json();
      setPaymentStatus(data.status);
      setPaymentData(data);
      
      // Payment confirmed, create sale
      await createSaleAfterPayment(paymentId);
    } catch (e: any) {
      setCheckoutError(e?.message ?? "Failed to confirm payment");
    } finally {
      setCheckoutLoading(false);
      setCheckoutLoading(false);
    }
  }

  // Keyboard shortcuts
  useEffect(() => {
    const handleKeyPress = (e: KeyboardEvent) => {
      // Ctrl/Cmd + K to focus search
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault();
        document.getElementById("search-input")?.focus();
      }
      // Escape to clear search
      if (e.key === "Escape") {
        setSearchQuery("");
      }
    };
    window.addEventListener("keydown", handleKeyPress);
    return () => window.removeEventListener("keydown", handleKeyPress);
  }, []);

  if (!companyId) {
    return null;
  }

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100">
      {/* Background */}
      <div className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
        <div className="absolute -top-40 left-1/2 h-[520px] w-[520px] -translate-x-1/2 rounded-full bg-zinc-800/20 blur-3xl" />
        <div className="absolute -bottom-40 right-[-120px] h-[520px] w-[520px] rounded-full bg-zinc-700/10 blur-3xl" />
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,rgba(255,255,255,0.06),transparent_55%)]" />
        <div className="absolute inset-0 bg-[linear-gradient(to_bottom,rgba(0,0,0,0.55),rgba(0,0,0,0.9))]" />
      </div>

      <div className="mx-auto max-w-7xl px-6 py-8">
        {/* Header */}
        <header className="mb-6 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <button
              onClick={() => setShowQboModal(true)}
              className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs text-zinc-300 hover:bg-white/7 transition"
            >
              <span className={`h-1.5 w-1.5 rounded-full ${qboStatus?.connected ? "bg-emerald-400/80" : "bg-red-400/80"}`} />
              {checkingConnection
                ? "Checking..."
                : qboStatus?.connected
                ? "QBO Connected"
                : "QBO Not Connected"}
            </button>
            <h1 className="mt-3 text-3xl font-semibold tracking-tight">Point of Sale</h1>
            <p className="mt-1 text-sm text-zinc-400">Company: {companyId}</p>
          </div>

          <div className="flex flex-col gap-3 md:flex-row md:items-end">
            <Field label="Location">
              <select
                value={locationId}
                onChange={(e) => setLocationId(e.target.value)}
                className="w-full rounded-xl bg-white/5 px-3 py-2 text-sm text-zinc-100 outline-none ring-1 ring-white/10 focus:ring-2 focus:ring-white/20"
              >
                <option value="default">default</option>
                <option value="store-2">store-2</option>
                <option value="store-3">store-3</option>
              </select>
            </Field>

            <button
              onClick={syncQbo}
              disabled={syncingCatalog}
              className="inline-flex items-center justify-center gap-2 rounded-xl border border-white/10 bg-white/5 px-4 py-2 text-sm font-medium text-zinc-100 hover:bg-white/7 disabled:opacity-50"
            >
              {syncingCatalog ? "Syncing..." : "Sync QBO"}
            </button>

            <button
              onClick={clearCachedItems}
              className="inline-flex items-center justify-center gap-2 rounded-xl border border-red-500/20 bg-red-500/10 px-4 py-2 text-sm font-medium text-red-300 hover:bg-red-500/20"
              title="Clear cached items - QBO remains source of truth"
            >
              Clear Cache
            </button>

            <button
              onClick={loadItems}
              className="inline-flex items-center justify-center rounded-xl bg-white px-4 py-2 text-sm font-medium text-zinc-900 shadow-sm shadow-white/10 hover:bg-zinc-100"
            >
              Refresh
            </button>

            <button
              onClick={() => {
                clearCompanyId();
                router.push("/");
              }}
              className="inline-flex items-center justify-center gap-2 rounded-xl border border-white/10 bg-white/5 px-4 py-2 text-sm font-medium text-zinc-100 hover:bg-white/7"
            >
              <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
                <polyline points="16 17 21 12 16 7" />
                <line x1="21" y1="12" x2="9" y2="12" />
              </svg>
              Logout
            </button>
          </div>
        </header>

        {/* Main */}
        <div className="grid gap-6 lg:grid-cols-3">
          {/* Items */}
          <section className="lg:col-span-2">
            <GlassCard
              title="Items"
              subtitle={loadingItems ? "Loading…" : `${filteredItems.length} of ${items.length} item(s)`}
              right={
                <button
                  onClick={() => setShowSalesHistory(!showSalesHistory)}
                  className="text-xs text-zinc-400 hover:text-zinc-200"
                >
                  {showSalesHistory ? "Hide" : "Show"} Sales
                </button>
              }
            >
              {/* Search and Filters */}
              <div className="mb-4 space-y-3">
                <div className="relative">
                  <input
                    id="search-input"
                    type="text"
                    placeholder="Search items (Ctrl+K)..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="w-full rounded-xl bg-white/5 px-4 py-2 pl-10 text-sm text-zinc-100 outline-none ring-1 ring-white/10 placeholder:text-zinc-500 focus:ring-2 focus:ring-white/20"
                  />
                  <svg
                    className="absolute left-3 top-2.5 h-5 w-5 text-zinc-500"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                  </svg>
                  {searchQuery && (
                    <button
                      onClick={() => setSearchQuery("")}
                      className="absolute right-3 top-2.5 text-zinc-500 hover:text-zinc-300"
                    >
                      ×
                    </button>
                  )}
                </div>

                {itemTypes.length > 0 && (
                  <div className="flex flex-wrap gap-2">
                    <button
                      onClick={() => setItemTypeFilter("all")}
                      className={`rounded-lg px-3 py-1 text-xs font-medium transition ${
                        itemTypeFilter === "all"
                          ? "bg-white/10 text-zinc-100"
                          : "bg-white/5 text-zinc-400 hover:bg-white/7"
                      }`}
                    >
                      All
                    </button>
                    {itemTypes.map((type) => (
                      <button
                        key={type}
                        onClick={() => setItemTypeFilter(type)}
                        className={`rounded-lg px-3 py-1 text-xs font-medium transition ${
                          itemTypeFilter === type
                            ? "bg-white/10 text-zinc-100"
                            : "bg-white/5 text-zinc-400 hover:bg-white/7"
                        }`}
                      >
                        {type}
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {itemsError && <Alert kind="error" text={itemsError} />}

              {/* Sales History Toggle */}
              {showSalesHistory && (
                <div className="mb-4 rounded-2xl border border-white/10 bg-white/5 p-4">
                  <div className="mb-2 flex items-center justify-between">
                    <h3 className="text-sm font-semibold">Recent Sales</h3>
                    <button
                      onClick={loadRecentSales}
                      className="text-xs text-zinc-400 hover:text-zinc-200"
                    >
                      Refresh
                    </button>
                  </div>
                  {loadingSales ? (
                    <div className="text-xs text-zinc-500">Loading...</div>
                  ) : recentSales.length === 0 ? (
                    <div className="text-xs text-zinc-500">No recent sales</div>
                  ) : (
                    <div className="space-y-2 max-h-64 overflow-y-auto">
                      {recentSales.map((sale) => (
                        <div
                          key={sale.sale_id}
                          className="flex items-center justify-between rounded-lg bg-zinc-950/40 p-2 text-xs"
                        >
                          <div className="flex-1 min-w-0">
                            <div className="font-medium truncate">{sale.doc_number || sale.sale_id}</div>
                            <div className="text-zinc-500 text-[10px]">
                              {sale.location_id && sale.location_id !== "default" && (
                                <span className="mr-2">{sale.location_id}</span>
                              )}
                              {sale.status} • KES {sale.total.toFixed(2)}
                              {sale.created_at && (
                                <span className="ml-2">
                                  {new Date(sale.created_at).toLocaleTimeString()}
                                </span>
                              )}
                            </div>
                          </div>
                          <div className={`rounded px-2 py-0.5 text-[10px] ${
                            sale.status === "synced"
                              ? "bg-emerald-500/20 text-emerald-300"
                              : sale.status === "failed"
                              ? "bg-red-500/20 text-red-300"
                              : "bg-yellow-500/20 text-yellow-300"
                          }`}>
                            {sale.status}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* Items Grid */}
              <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
                {filteredItems.length === 0 ? (
                  <div className="col-span-full rounded-2xl border border-white/10 bg-white/5 p-8 text-center">
                    <div className="text-sm text-zinc-400">
                      {searchQuery || itemTypeFilter !== "all"
                        ? "No items match your filters"
                        : "No items available"}
                    </div>
                  </div>
                ) : (
                  filteredItems.map((it) => (
                    <button
                      key={it.qbo_item_id}
                      onClick={() => addToCart(it)}
                      className="group relative overflow-hidden rounded-2xl border border-white/10 bg-white/5 p-4 text-left transition hover:bg-white/7 hover:border-white/15"
                    >
                      <div className="pointer-events-none absolute inset-0 opacity-0 transition group-hover:opacity-100">
                        <div className="absolute -left-24 -top-24 h-64 w-64 rounded-full bg-white/10 blur-2xl" />
                      </div>

                      <div className="relative flex items-start justify-between gap-3">
                        <div className="min-w-0 flex-1">
                          <div className="truncate text-sm font-medium text-zinc-100">{it.name}</div>
                          <div className="mt-1 text-xs text-zinc-500">
                            <span className="text-zinc-400">#{it.qbo_item_id}</span>
                            {it.sku && (
                              <>
                                <span className="mx-2">•</span>
                                <span>SKU: {it.sku}</span>
                              </>
                            )}
                            <span className="mx-2">•</span>
                            <span>{it.type}</span>
                            {it.qty_on_hand != null && (
                              <>
                                <span className="mx-2">•</span>
                                <span>Stock: {it.qty_on_hand}</span>
                              </>
                            )}
                          </div>
                        </div>
                        <div className="shrink-0 text-sm font-semibold text-zinc-100">
                          ${Number(it.unit_price ?? 0).toFixed(2)}
                        </div>
                      </div>

                      <div className="relative mt-3 inline-flex items-center gap-2 text-xs text-zinc-500">
                        <span className="h-1.5 w-1.5 rounded-full bg-zinc-400/60" />
                        Add to cart
                      </div>
                    </button>
                  ))
                )}
              </div>
            </GlassCard>
          </section>

          {/* Cart */}
          <aside className="lg:sticky lg:top-6 lg:self-start">
            <GlassCard
              title="Cart"
              subtitle={`${cart.length} line(s) • ${itemCount} item(s)`}
            >
              <Field label="Customer (Optional)">
                <div className="relative">
                  <div className="flex gap-2">
                    <div className="relative flex-1">
                      <input
                        value={customerName}
                        onChange={(e) => {
                          setCustomerName(e.target.value);
                          setCustomerSearch(e.target.value);
                          setSelectedCustomerId(null);
                        }}
                        onFocus={(e) => {
                          e.stopPropagation();
                          setShowCustomerModal(true);
                        }}
                        placeholder="Search or enter customer name"
                        className="w-full rounded-xl bg-white/5 px-3 py-2 text-sm text-zinc-100 outline-none ring-1 ring-white/10 placeholder:text-zinc-500 focus:ring-2 focus:ring-white/20"
                      />
                      {selectedCustomerId && (
                        <div className="absolute right-2 top-1/2 -translate-y-1/2">
                          <span className="text-xs text-emerald-400">✓</span>
                        </div>
                      )}
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setShowCustomerModal(true);
                      }}
                      className="rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-zinc-300 hover:bg-white/7"
                      title="Browse customers"
                    >
                      <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                        <circle cx="11" cy="11" r="8"></circle>
                        <path d="m21 21-4.35-4.35"></path>
                      </svg>
                    </button>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        syncCustomers();
                      }}
                      disabled={syncingCustomers}
                      className="rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-zinc-300 hover:bg-white/7 disabled:opacity-50"
                      title="Sync customers from QBO"
                    >
                      {syncingCustomers ? "..." : "↻"}
                    </button>
                  </div>
                  
                </div>
              </Field>

              <Field label="Receipt (DocNumber)">
                <input
                  value={docNumber}
                  onChange={(e) => setDocNumber(e.target.value)}
                  className="w-full rounded-xl bg-white/5 px-3 py-2 text-sm text-zinc-100 outline-none ring-1 ring-white/10 placeholder:text-zinc-500 focus:ring-2 focus:ring-white/20"
                  placeholder="POS-0001"
                />
              </Field>

              <div className="mt-4 space-y-3">
                {cart.length === 0 ? (
                  <EmptyState title="Cart is empty" subtitle="Add items from the list to begin." />
                ) : (
                  cart.map((ln) => (
                    <div
                      key={ln.qbo_item_id}
                      className="rounded-2xl border border-white/10 bg-white/5 p-3"
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0 flex-1">
                          <div className="truncate text-sm font-medium">{ln.name}</div>
                          <div className="text-xs text-zinc-500">#{ln.qbo_item_id}</div>
                        </div>
                        <button
                          onClick={() => removeFromCart(ln.qbo_item_id)}
                          className="shrink-0 text-zinc-500 hover:text-red-400"
                          title="Remove item"
                        >
                          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                            <line x1="18" y1="6" x2="6" y2="18"></line>
                            <line x1="6" y1="6" x2="18" y2="18"></line>
                          </svg>
                        </button>
                      </div>

                      <div className="mt-3 flex items-center justify-between gap-3">
                        <div className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-zinc-950/40 p-1">
                          <QtyButton label="Decrease" onClick={() => updateQty(ln.qbo_item_id, ln.qty - 1)}>
                            −
                          </QtyButton>
                          <input
                            value={ln.qty}
                            onChange={(e) => updateQty(ln.qbo_item_id, Number(e.target.value || 0))}
                            className="w-14 rounded-lg bg-transparent px-2 py-1 text-center text-sm text-zinc-100 outline-none"
                            type="number"
                            min={0}
                          />
                          <QtyButton label="Increase" onClick={() => updateQty(ln.qbo_item_id, ln.qty + 1)}>
                            +
                          </QtyButton>
                        </div>

                        <div className="text-sm font-semibold text-zinc-300">
                          ${(ln.qty * (ln.unit_price ?? 0)).toFixed(2)}
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>

              <div className="mt-4 rounded-2xl border border-white/10 bg-white/5 p-4">
                <div className="flex items-center justify-between">
                  <div className="text-sm text-zinc-400">Total</div>
                  <div className="text-xl font-semibold tracking-tight">${total.toFixed(2)}</div>
                </div>
              </div>

              {checkoutError && (
                <div className="mt-4">
                  <Alert kind="error" text={checkoutError} />
                </div>
              )}
              {checkoutResult && (
                <div className="mt-4">
                  <Alert
                    kind="success"
                    text={`Synced! Sale ID: ${checkoutResult.sale_id.slice(0, 8)}... • QBO: ${checkoutResult.qbo_salesreceipt_id || "Pending"}`}
                  />
                </div>
              )}

              <div className="mt-4 grid grid-cols-2 gap-2">
                <button
                  onClick={clearCart}
                  className="rounded-xl border border-white/10 bg-white/5 px-4 py-2 text-sm text-zinc-100 hover:bg-white/7 disabled:opacity-50"
                  disabled={cart.length === 0 || checkoutLoading}
                >
                  Clear
                </button>
                <button
                  onClick={checkout}
                  className="rounded-xl bg-white px-4 py-2 text-sm font-semibold text-zinc-900 shadow-sm shadow-white/10 hover:bg-zinc-100 disabled:opacity-50"
                  disabled={cart.length === 0 || checkoutLoading}
                >
                  {checkoutLoading ? "Processing…" : "Checkout"}
                </button>
              </div>

              <div className="mt-4 text-xs text-zinc-500">
                Uses DocNumber + Location for idempotency.
              </div>
            </GlassCard>
          </aside>
        </div>
      </div>

      {/* QBO Connection Modal */}
      {showQboModal && (
        <QboConnectionModal
          companyId={companyId!}
          qboStatus={qboStatus}
          qboDetails={qboDetails}
          checkingConnection={checkingConnection}
          onClose={() => setShowQboModal(false)}
          onConnect={connectToQbo}
          onTest={testConnection}
          onRefresh={checkQboStatus}
        />
      )}

      {/* Customer Selection Modal */}
      {showCustomerModal && (
        <CustomerModal
          companyId={companyId!}
          customers={customers}
          loadingCustomers={loadingCustomers}
          customerSearch={customerSearch}
          onSearchChange={setCustomerSearch}
          onSelect={(customer) => {
            setSelectedCustomerId(customer.qbo_customer_id);
            setCustomerName(customer.display_name);
            setShowCustomerModal(false);
          }}
          onSync={syncCustomers}
          syncingCustomers={syncingCustomers}
          onClose={() => {
            setShowCustomerModal(false);
            setCustomerSearch("");
          }}
        />
      )}

      {/* Payment Method Selection & Status Modal */}
      {showPaymentModal && (
        <PaymentModal
          companyId={companyId!}
          total={total}
          customerPhone={customers.find((c) => c.qbo_customer_id === selectedCustomerId)?.phone || null}
          selectedMethod={selectedPaymentMethod}
          paymentId={paymentId}
          paymentStatus={paymentStatus}
          paymentData={paymentData}
          pollingPayment={pollingPayment}
          checkoutLoading={checkoutLoading}
          checkoutError={checkoutError}
          paymentReference={paymentReference}
          onPaymentReferenceChange={setPaymentReference}
          qboPaymentMethods={qboPaymentMethods}
          loadingPaymentMethods={loadingPaymentMethods}
          selectedQboPaymentMethodId={selectedQboPaymentMethodId}
          onQboPaymentMethodChange={setSelectedQboPaymentMethodId}
          onSelectMethod={initiatePayment}
          onConfirmManual={confirmManualPayment}
          onClose={() => {
            setShowPaymentModal(false);
            setSelectedPaymentMethod(null);
            setPaymentId(null);
            setPaymentStatus(null);
            setPaymentData(null);
            setPollingPayment(false);
            setPaymentReference("");
            setSelectedQboPaymentMethodId(null);
            setSelectedPaymentMethod(null);
            setCheckoutError(null);
            setCheckoutLoading(false);
          }}
        />
      )}

      <SelfTest />
    </div>
  );
}

function PaymentModal({
  companyId,
  total,
  customerPhone,
  selectedMethod,
  paymentId,
  paymentStatus,
  paymentData,
  pollingPayment,
  checkoutLoading,
  checkoutError,
  paymentReference,
  onPaymentReferenceChange,
  qboPaymentMethods,
  loadingPaymentMethods,
  selectedQboPaymentMethodId,
  onQboPaymentMethodChange,
  onSelectMethod,
  onConfirmManual,
  onClose,
}: {
  companyId: string;
  total: number;
  customerPhone: string | null;
  selectedMethod: string | null;
  paymentId: string | null;
  paymentStatus: string | null;
  paymentData: any;
  pollingPayment: boolean;
  checkoutLoading: boolean;
  checkoutError: string | null;
  paymentReference: string;
  onPaymentReferenceChange: (ref: string) => void;
  qboPaymentMethods: Array<{id: string; name: string; active: boolean; type: string}>;
  loadingPaymentMethods: boolean;
  selectedQboPaymentMethodId: string | null;
  onQboPaymentMethodChange: (id: string | null) => void;
  onSelectMethod: (method: string) => void;
  onConfirmManual: () => void;
  onClose: () => void;
}) {
  const [qboMethodsExpanded, setQboMethodsExpanded] = useState(false);

  // Only M-PESA STK as a payment rail
  const paymentRails = [
    {
      id: "MPESA_STK",
      name: "M-PESA STK Push",
      description: "Customer enters PIN on their phone",
      icon: "📱",
      requiresPhone: true,
      flowType: "PUSH",
    },
  ];

  // If payment is in progress, show status
  if (paymentId && paymentStatus) {
    const isManual = paymentData?.flow_type === "MANUAL";
    const isConfirmed = paymentStatus === "CONFIRMED";
    const isPending = paymentStatus === "PENDING";
    const isFailed = ["FAILED", "CANCELLED", "EXPIRED"].includes(paymentStatus);
    
    // Parse instructions if it's a string
    let instructions = paymentData?.instructions;
    if (instructions && typeof instructions === 'string') {
      try {
        instructions = JSON.parse(instructions);
      } catch {
        instructions = null;
      }
    } else if (!instructions && paymentData?.instructions) {
      instructions = paymentData.instructions;
    }

    return (
      <div 
        className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm" 
        onClick={onClose}
      >
        <div 
          className="relative w-full max-w-2xl rounded-3xl border border-white/10 bg-zinc-900 p-6 shadow-2xl" 
          onClick={(e) => e.stopPropagation()}
        >
          <button
            onClick={onClose}
            className="absolute right-4 top-4 text-zinc-500 hover:text-zinc-300"
          >
            <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <line x1="18" y1="6" x2="6" y2="18"></line>
              <line x1="6" y1="6" x2="18" y2="18"></line>
            </svg>
          </button>

          <h2 className="mb-4 text-xl font-semibold">Payment Status</h2>

          {isConfirmed && (
            <div className="mb-4 rounded-xl border border-emerald-500/20 bg-emerald-500/10 p-4">
              <div className="flex items-center gap-2 text-emerald-400">
                <span className="text-2xl">✓</span>
                <span className="font-medium">Payment Confirmed</span>
              </div>
              <div className="mt-2 text-sm text-zinc-400">
                Creating sale in QBO...
              </div>
            </div>
          )}

          {isPending && isManual && instructions && (
            <div className="mb-4 space-y-4">
              <div className="rounded-xl border border-yellow-500/20 bg-yellow-500/10 p-4">
                <div className="flex items-center gap-2 text-yellow-400">
                  <span className="text-xl">⏳</span>
                  <span className="font-medium">Awaiting Payment</span>
                </div>
                <div className="mt-2 text-sm text-zinc-300">
                  Follow the instructions below to complete payment
                </div>
              </div>

              <div className="rounded-xl border border-white/10 bg-white/5 p-4">
                <h3 className="mb-2 font-medium text-zinc-100">
                  {instructions.title}
                </h3>
                <div className="space-y-2">
                  {instructions.steps?.map((step: string, idx: number) => (
                    <div key={idx} className="flex gap-2 text-sm text-zinc-300">
                      <span className="text-zinc-500">{idx + 1}.</span>
                      <span>{step}</span>
                    </div>
                  ))}
                </div>
                {paymentData?.reference_code && (
                  <div className="mt-4 rounded-lg border border-white/10 bg-white/5 p-3">
                    <div className="text-xs text-zinc-500">Reference Code</div>
                    <div className="mt-1 font-mono text-lg font-semibold text-zinc-100">
                      {paymentData.reference_code}
                    </div>
                  </div>
                )}
              </div>

              <div className="mt-4 space-y-2">
                <label className="block text-sm font-medium text-zinc-300">
                  Payment Reference Number
                </label>
                <input
                  type="text"
                  value={paymentReference}
                  onChange={(e) => onPaymentReferenceChange(e.target.value)}
                  placeholder="Enter payment reference (e.g., M-PESA confirmation code)"
                  className="w-full rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-sm text-zinc-100 placeholder:text-zinc-500 focus:border-emerald-500/50 focus:outline-none focus:ring-1 focus:ring-emerald-500/50"
                />
                <p className="text-xs text-zinc-500">
                  This reference will be added to the sales receipt in QuickBooks
                </p>
              </div>

              <button
                onClick={onConfirmManual}
                disabled={checkoutLoading}
                className="w-full rounded-xl bg-emerald-500 px-4 py-3 text-sm font-semibold text-white hover:bg-emerald-600 disabled:opacity-50"
              >
                {checkoutLoading ? "Confirming..." : "Mark Payment as Confirmed"}
              </button>
            </div>
          )}

          {isPending && !isManual && (
            <div className="mb-4 rounded-xl border border-blue-500/20 bg-blue-500/10 p-4">
              <div className="flex items-center gap-2 text-blue-400">
                <span className="text-xl animate-pulse">⏳</span>
                <span className="font-medium">Waiting for Payment</span>
              </div>
              <div className="mt-2 text-sm text-zinc-300">
                {pollingPayment 
                  ? "Please check your phone and enter your M-PESA PIN. We're checking payment status..."
                  : "Please check your phone and enter your M-PESA PIN"}
              </div>
              {paymentData?.checkout_id && (
                <div className="mt-2 text-xs text-zinc-500">
                  Checkout ID: {paymentData.checkout_id.slice(0, 20)}...
                </div>
              )}
            </div>
          )}

          {isFailed && (
            <div className="mb-4 rounded-xl border border-red-500/20 bg-red-500/10 p-4">
              <div className="flex items-center gap-2 text-red-400">
                <span className="text-xl">✗</span>
                <span className="font-medium">Payment {paymentStatus}</span>
              </div>
              <div className="mt-2 text-sm text-zinc-300">
                {paymentData?.provider_info?.result_desc || "Payment could not be completed"}
              </div>
            </div>
          )}

          {checkoutError && (
            <div className="mb-4 rounded-xl border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-400">
              {checkoutError}
            </div>
          )}

          <div className="mt-4 flex gap-2">
            <button
              onClick={onClose}
              className="flex-1 rounded-xl border border-white/10 bg-white/5 px-4 py-2 text-sm text-zinc-100 hover:bg-white/7"
            >
              {isConfirmed ? "Close" : "Cancel"}
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Show payment method selection
  return (
    <div 
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm" 
      onClick={onClose}
    >
      <div 
        className="relative w-full max-w-2xl max-h-[90vh] rounded-3xl border border-white/10 bg-zinc-900 shadow-2xl flex flex-col" 
        onClick={(e) => e.stopPropagation()}
      >
        <div className="relative flex-1 overflow-y-auto p-6">
        <button
          onClick={onClose}
          className="absolute right-6 top-6 z-10 text-zinc-500 hover:text-zinc-300"
        >
          <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <line x1="18" y1="6" x2="6" y2="18"></line>
            <line x1="6" y1="6" x2="18" y2="18"></line>
          </svg>
        </button>

        <h2 className="mb-2 text-xl font-semibold">Select Payment Method</h2>
        <div className="mb-6 text-sm text-zinc-400">
          Total: <span className="font-semibold text-zinc-100">KES {total.toFixed(2)}</span>
        </div>

        {checkoutError && (
          <div className="mb-4 rounded-xl border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-400">
            {checkoutError}
          </div>
        )}

        {/* Payment Rails */}
        <div className="space-y-4">
          {/* M-PESA STK Push Rail */}
          <div>
            <h3 className="mb-2 text-sm font-medium text-zinc-400">Payment Rails</h3>
            <div className="space-y-2">
              {paymentRails.map((method) => (
                <button
                  key={method.id}
                  onClick={() => onSelectMethod(method.id)}
                  disabled={checkoutLoading || (method.requiresPhone && !customerPhone)}
                  className="w-full rounded-xl border border-white/10 bg-white/5 p-4 text-left transition hover:bg-white/7 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <div className="flex items-start gap-3">
                    <span className="text-2xl">{method.icon}</span>
                    <div className="flex-1">
                      <div className="font-medium text-zinc-100">{method.name}</div>
                      <div className="mt-0.5 text-xs text-zinc-500">{method.description}</div>
                      {method.requiresPhone && !customerPhone && (
                        <div className="mt-1 text-xs text-yellow-400">
                          Requires customer phone number
                        </div>
                      )}
                    </div>
                    {selectedMethod === method.id && checkoutLoading && (
                      <span className="text-zinc-400">...</span>
                    )}
                  </div>
                </button>
              ))}
            </div>
          </div>

          {/* QBO Payment Methods Rail - Collapsible */}
          <div>
            <button
              onClick={() => setQboMethodsExpanded(!qboMethodsExpanded)}
              className="mb-2 flex w-full items-center justify-between text-sm font-medium text-zinc-400 hover:text-zinc-300"
            >
              <span>QuickBooks Payment Methods</span>
              <svg
                xmlns="http://www.w3.org/2000/svg"
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className={`transition-transform ${qboMethodsExpanded ? "rotate-180" : ""}`}
              >
                <polyline points="6 9 12 15 18 9"></polyline>
              </svg>
            </button>
            {qboMethodsExpanded && (
              <>
                {loadingPaymentMethods ? (
                  <div className="text-sm text-zinc-400">Loading payment methods...</div>
                ) : qboPaymentMethods.length > 0 ? (
                  <div className="space-y-2">
                    {qboPaymentMethods.map((qboMethod) => {
                      const isSelected = selectedMethod === `QBO_MANUAL` && selectedQboPaymentMethodId === qboMethod.id;
                      return (
                        <button
                          key={qboMethod.id}
                          onClick={() => {
                            onQboPaymentMethodChange(qboMethod.id);
                            onSelectMethod("QBO_MANUAL");
                            // Auto-set payment reference for Cash
                            if (qboMethod.name.toLowerCase() === "cash") {
                              onPaymentReferenceChange("REF-CASH");
                            } else {
                              onPaymentReferenceChange("");
                            }
                          }}
                          disabled={checkoutLoading}
                          className={`w-full rounded-xl border p-4 text-left transition ${
                            isSelected
                              ? "border-emerald-500/50 bg-emerald-500/10"
                              : "border-white/10 bg-white/5 hover:bg-white/7"
                          } disabled:opacity-50 disabled:cursor-not-allowed`}
                        >
                          <div className="flex items-start gap-3">
                            <span className="text-2xl">💳</span>
                            <div className="flex-1">
                              <div className="font-medium text-zinc-100">{qboMethod.name}</div>
                              <div className="mt-0.5 text-xs text-zinc-500">
                                Manual payment method
                              </div>
                            </div>
                            {isSelected && checkoutLoading && (
                              <span className="text-zinc-400">...</span>
                            )}
                          </div>
                        </button>
                      );
                    })}
                  </div>
                ) : (
                  <div className="rounded-xl border border-yellow-500/20 bg-yellow-500/10 p-3 text-sm text-yellow-400">
                    No QBO payment methods available. Make sure you&apos;re connected to QuickBooks.
                  </div>
                )}
              </>
            )}
          </div>
        </div>

        {/* Payment Reference Input for QBO methods only */}
        {selectedMethod === "QBO_MANUAL" && selectedQboPaymentMethodId && !paymentId && (() => {
          const selectedMethodName = qboPaymentMethods.find(pm => pm.id === selectedQboPaymentMethodId)?.name || "";
          const isCash = selectedMethodName.toLowerCase() === "cash";
          const hasReference = paymentReference && paymentReference.trim() !== "";
          
          return (
            <div className="mt-4 space-y-2">
              <label className="block text-sm font-medium text-zinc-300">
                Payment Reference Number {!isCash && <span className="text-red-400">*</span>}
              </label>
              <input
                type="text"
                value={paymentReference}
                onChange={(e) => onPaymentReferenceChange(e.target.value)}
                onKeyDown={(e) => {
                  // Auto-proceed on Enter if reference is valid
                  if (e.key === "Enter" && (isCash || paymentReference.trim() !== "")) {
                    e.preventDefault();
                    if (selectedMethod === "QBO_MANUAL" && selectedQboPaymentMethodId && !checkoutLoading) {
                      onSelectMethod("QBO_MANUAL"); // This will trigger payment initiation
                    }
                  }
                }}
                placeholder={isCash ? "REF-CASH (default)" : "Enter payment reference (e.g., receipt number, confirmation code)"}
                className="w-full rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-sm text-zinc-100 placeholder:text-zinc-500 focus:border-emerald-500/50 focus:outline-none focus:ring-1 focus:ring-emerald-500/50"
                required={!isCash}
              />
              <p className="text-xs text-zinc-500">
                {isCash 
                  ? "Cash payments default to REF-CASH. Press Enter or click 'Initiate Payment' to proceed."
                  : "This reference will be added to the sales receipt in QuickBooks. Press Enter to proceed."}
              </p>
              {(isCash || hasReference) && (
                <button
                  onClick={() => {
                    if (selectedMethod === "QBO_MANUAL" && selectedQboPaymentMethodId && !checkoutLoading) {
                      onSelectMethod("QBO_MANUAL"); // Trigger payment initiation
                    }
                  }}
                  disabled={checkoutLoading || (!isCash && !hasReference)}
                  className="mt-2 w-full rounded-xl bg-emerald-500 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-600 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {checkoutLoading ? "Initiating..." : "Initiate Payment"}
                </button>
              )}
            </div>
          );
        })()}
        </div>

        {/* Fixed footer with buttons */}
        <div className="border-t border-white/10 p-6">
          <div className="flex gap-2">
            <button
              onClick={onClose}
              className="flex-1 rounded-xl border border-white/10 bg-white/5 px-4 py-2 text-sm text-zinc-100 hover:bg-white/7"
            >
              Cancel
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

function CustomerModal({
  companyId,
  customers,
  loadingCustomers,
  customerSearch,
  onSearchChange,
  onSelect,
  onSync,
  syncingCustomers,
  onClose,
}: {
  companyId: string;
  customers: Customer[];
  loadingCustomers: boolean;
  customerSearch: string;
  onSearchChange: (value: string) => void;
  onSelect: (customer: Customer) => void;
  onSync: () => void;
  syncingCustomers: boolean;
  onClose: () => void;
}) {
  return (
    <div 
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm" 
      onClick={onClose}
      data-customer-modal-backdrop
    >
      <div 
        className="relative w-full max-w-2xl rounded-3xl border border-white/10 bg-zinc-900 p-6 shadow-2xl" 
        onClick={(e) => e.stopPropagation()}
        data-customer-modal
      >
        <button
          onClick={onClose}
          className="absolute right-4 top-4 text-zinc-500 hover:text-zinc-300"
        >
          <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <line x1="18" y1="6" x2="6" y2="18"></line>
            <line x1="6" y1="6" x2="18" y2="18"></line>
          </svg>
        </button>

        <h2 className="mb-4 text-xl font-semibold">Select Customer</h2>

        <div className="mb-4 flex gap-2">
          <input
            type="text"
            value={customerSearch}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search customers by name, email, or company..."
            className="flex-1 rounded-xl bg-white/5 px-4 py-2 text-sm text-zinc-100 outline-none ring-1 ring-white/10 placeholder:text-zinc-500 focus:ring-2 focus:ring-white/20"
            autoFocus
          />
          <button
            onClick={onSync}
            disabled={syncingCustomers}
            className="rounded-xl border border-white/10 bg-white/5 px-4 py-2 text-sm font-medium text-zinc-100 hover:bg-white/7 disabled:opacity-50"
          >
            {syncingCustomers ? "Syncing..." : "Sync from QBO"}
          </button>
        </div>

        <div className="max-h-96 overflow-auto">
          {loadingCustomers ? (
            <div className="py-8 text-center text-sm text-zinc-400">Loading customers...</div>
          ) : customers.length === 0 ? (
            <div className="py-8 text-center text-sm text-zinc-400">
              {customerSearch ? "No customers found" : "No customers. Sync from QBO to get started."}
            </div>
          ) : (
            <div className="space-y-1">
              {customers.map((c) => (
                <button
                  key={c.qbo_customer_id}
                  onClick={() => onSelect(c)}
                  className="w-full rounded-xl border border-white/10 bg-white/5 p-3 text-left transition hover:bg-white/7"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0 flex-1">
                      <div className="font-medium text-zinc-100">{c.display_name}</div>
                      {c.company_name && (
                        <div className="mt-0.5 text-xs text-zinc-500">{c.company_name}</div>
                      )}
                      <div className="mt-1 flex flex-wrap gap-2 text-xs text-zinc-500">
                        {c.email && <span>{c.email}</span>}
                        {c.phone && <span>• {c.phone}</span>}
                        {c.balance != null && c.balance > 0 && (
                          <span className="text-yellow-400">• Balance: ${c.balance.toFixed(2)}</span>
                        )}
                      </div>
                    </div>
                    {!c.active && (
                      <span className="shrink-0 rounded-full bg-red-500/20 px-2 py-0.5 text-xs text-red-300">
                        Inactive
                      </span>
                    )}
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function QboConnectionModal({
  companyId,
  qboStatus,
  qboDetails,
  checkingConnection,
  onClose,
  onConnect,
  onTest,
  onRefresh,
}: {
  companyId: string;
  qboStatus: { connected: boolean; realm_id?: string; expires_at?: string } | null;
  qboDetails: any;
  checkingConnection: boolean;
  onClose: () => void;
  onConnect: () => void;
  onTest: () => void;
  onRefresh: () => void;
}) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
      <div className="relative w-full max-w-md rounded-3xl border border-white/10 bg-zinc-900 p-6 shadow-2xl">
        <button
          onClick={onClose}
          className="absolute right-4 top-4 text-zinc-500 hover:text-zinc-300"
        >
          <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <line x1="18" y1="6" x2="6" y2="18"></line>
            <line x1="6" y1="6" x2="18" y2="18"></line>
          </svg>
        </button>

        <h2 className="mb-4 text-xl font-semibold">QuickBooks Online Connection</h2>

        <div className="mb-6 space-y-4">
          <div>
            <div className="mb-2 text-sm text-zinc-400">Company ID</div>
            <div className="rounded-lg bg-white/5 px-3 py-2 text-sm font-mono text-zinc-200">
              {companyId}
            </div>
          </div>

          <div>
            <div className="mb-2 text-sm text-zinc-400">Connection Status</div>
            <div className="flex items-center gap-2">
              <span
                className={`h-2 w-2 rounded-full ${
                  qboStatus?.connected ? "bg-emerald-400" : "bg-red-400"
                }`}
              />
              <span className="text-sm font-medium">
                {qboStatus?.connected ? "Connected to QBO Sandbox" : "Not Connected"}
              </span>
            </div>
          </div>

          {qboStatus?.connected && qboDetails && (
            <>
              {qboDetails.realm_id && (
                <div>
                  <div className="mb-2 text-sm text-zinc-400">Realm ID (Company ID)</div>
                  <div className="rounded-lg bg-white/5 px-3 py-2 text-sm font-mono text-zinc-200">
                    {qboDetails.realm_id}
                  </div>
                </div>
              )}

              {qboDetails.expires_at && (
                <div>
                  <div className="mb-2 text-sm text-zinc-400">Token Expires</div>
                  <div className="rounded-lg bg-white/5 px-3 py-2 text-sm text-zinc-200">
                    {new Date(qboDetails.expires_at).toLocaleString()}
                  </div>
                </div>
              )}
            </>
          )}
        </div>

        <div className="flex flex-col gap-2">
          {!qboStatus?.connected ? (
            <button
              onClick={onConnect}
              className="w-full rounded-xl bg-white px-4 py-3 text-sm font-semibold text-zinc-900 shadow-sm shadow-white/10 hover:bg-zinc-100"
            >
              Connect to QuickBooks Sandbox
            </button>
          ) : (
            <>
              <button
                onClick={onTest}
                disabled={checkingConnection}
                className="w-full rounded-xl bg-emerald-600 px-4 py-3 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
              >
                {checkingConnection ? "Testing..." : "Test Connection (Sync QBO)"}
              </button>
              <button
                onClick={onConnect}
                className="w-full rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-sm font-medium text-zinc-100 hover:bg-white/7"
              >
                Reconnect to QuickBooks
              </button>
            </>
          )}

          <button
            onClick={onRefresh}
            disabled={checkingConnection}
            className="w-full rounded-xl border border-white/10 bg-white/5 px-4 py-2 text-sm text-zinc-100 hover:bg-white/7 disabled:opacity-50"
          >
            {checkingConnection ? "Checking..." : "Refresh Status"}
          </button>
        </div>

        <div className="mt-4 text-xs text-zinc-500">
          <p>• Click &quot;Connect&quot; to authorize with QuickBooks Sandbox</p>
          <p>• &quot;Test Connection&quot; will sync all QBO data (items, customers, payment methods) to verify the connection</p>
          <p>• Tokens are automatically refreshed when needed</p>
        </div>
      </div>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <div className="mb-1 text-[11px] font-medium uppercase tracking-wide text-zinc-500">{label}</div>
      {children}
    </label>
  );
}

function GlassCard({
  title,
  subtitle,
  right,
  children,
}: {
  title: string;
  subtitle?: string;
  right?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-3xl border border-white/10 bg-white/5 shadow-[0_1px_0_rgba(255,255,255,0.06)] backdrop-blur-xl">
      <div className="flex items-start justify-between gap-4 border-b border-white/10 px-5 py-4">
        <div>
          <div className="text-base font-semibold tracking-tight text-zinc-100">{title}</div>
          {subtitle && <div className="mt-0.5 text-xs text-zinc-500">{subtitle}</div>}
        </div>
        {right}
      </div>
      <div className="p-5">{children}</div>
    </div>
  );
}

function Alert({ kind, text }: { kind: "error" | "success"; text: string }) {
  const cls =
    kind === "error"
      ? "border-red-500/20 bg-red-500/10 text-red-100"
      : "border-emerald-500/20 bg-emerald-500/10 text-emerald-100";

  return (
    <div className={`rounded-2xl border px-3 py-2 text-sm ${cls}`}>
      <div className="break-words leading-relaxed">{text}</div>
    </div>
  );
}

function EmptyState({ title, subtitle }: { title: string; subtitle: string }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
      <div className="text-sm font-medium text-zinc-200">{title}</div>
      <div className="mt-1 text-xs text-zinc-500">{subtitle}</div>
    </div>
  );
}

function QtyButton({
  children,
  onClick,
  label,
}: {
  children: React.ReactNode;
  onClick: () => void;
  label: string;
}) {
  return (
    <button
      aria-label={label}
      onClick={onClick}
      className="h-8 w-8 rounded-lg border border-white/10 bg-white/5 text-sm text-zinc-100 hover:bg-white/10"
      type="button"
    >
      {children}
    </button>
  );
}

function bumpDoc(doc: string) {
  const m = doc.match(/^(.*?)(\d+)\s*$/);
  if (!m) return doc;
  const prefix = m[1];
  const n = Number(m[2]);
  if (!Number.isFinite(n)) return doc;
  const next = String(n + 1).padStart(m[2].length, "0");
  return `${prefix}${next}`;
}

function SelfTest() {
  useEffect(() => {
    if (typeof window === "undefined") return;
    const qs = new URLSearchParams(window.location.search);
    if (!qs.has("__test")) return;

    console.assert(bumpDoc("POS-0001") === "POS-0002", "bumpDoc should increment with padding");
    console.assert(bumpDoc("ABC9") === "ABC10", "bumpDoc should increment simple numbers");
    console.assert(bumpDoc("NO-NUM") === "NO-NUM", "bumpDoc should no-op when no trailing number");
  }, []);

  return null;
}
