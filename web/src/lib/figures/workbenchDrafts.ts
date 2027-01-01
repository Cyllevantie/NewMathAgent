import type { WorkbenchItemState } from "../../types/figures";

let connection: Promise<IDBDatabase> | undefined;

function openDrafts(): Promise<IDBDatabase> {
  if (connection) return connection;
  connection = new Promise<IDBDatabase>((resolve, reject) => {
    const request = indexedDB.open("nma-figure-workbench", 1);
    request.onupgradeneeded = () => request.result.createObjectStore("drafts", { keyPath: "key" });
    request.onsuccess = () => {
      const db = request.result;
      db.onversionchange = () => { db.close(); connection = undefined; };
      resolve(db);
    };
    request.onerror = () => reject(request.error);
  }).catch((error) => {
    connection = undefined;
    throw error;
  });
  return connection;
}

export async function readWorkbenchDrafts(): Promise<WorkbenchItemState[]> {
  const db = await openDrafts();
  return new Promise((resolve, reject) => {
    const request = db.transaction("drafts").objectStore("drafts").getAll();
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

export async function storeWorkbenchDraftChanges(previous: WorkbenchItemState[], next: WorkbenchItemState[]) {
  const nextByKey = new Map(next.map((item) => [item.key, item]));
  const previousByKey = new Map(previous.map((item) => [item.key, item]));
  const removed = previous.filter((item) => !nextByKey.has(item.key));
  const changed = next.filter((item) => previousByKey.get(item.key) !== item);
  if (!removed.length && !changed.length) return;
  const db = await openDrafts();
  await new Promise<void>((resolve, reject) => {
    const tx = db.transaction("drafts", "readwrite");
    const store = tx.objectStore("drafts");
    for (const item of removed) store.delete(item.key);
    for (const item of changed) store.put(item);
    tx.oncomplete = () => resolve();
    tx.onerror = tx.onabort = () => reject(tx.error);
  });
}
