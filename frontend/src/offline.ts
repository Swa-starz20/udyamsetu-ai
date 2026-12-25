import { csrfToken } from './api'

export type Snapshot = { id: string; title: string; text: string; savedAt: string }
const ownerKey = 'udyam-offline-owner'
const databaseName = 'udyam-snapshots'

export function activeOwner() {
  return csrfToken() ? localStorage.getItem(ownerKey) : null
}

export function setOwner(owner: string | null) {
  if (owner) localStorage.setItem(ownerKey, owner)
  else localStorage.removeItem(ownerKey)
}

function database(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const open = indexedDB.open(databaseName, 1)
    open.onupgradeneeded = () => {
      const store = open.result.createObjectStore('snapshots', { keyPath: ['owner', 'id'] })
      store.createIndex('owner', 'owner')
    }
    open.onsuccess = () => resolve(open.result)
    open.onerror = () => reject(open.error)
  })
}

async function operate<T>(mode: IDBTransactionMode, run: (store: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const db = await database()
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction('snapshots', mode)
      const result = run(tx.objectStore('snapshots'))
      tx.oncomplete = () => resolve(result.result)
      tx.onerror = () => reject(tx.error)
      tx.onabort = () => reject(tx.error)
    })
  } finally { db.close() }
}

function verify(owner: string) {
  if (owner !== activeOwner()) throw new Error('offline_owner_unavailable')
}

export function saveSnapshot(owner: string, id: string, title: string, text: string) {
  verify(owner)
  return operate('readwrite', store => store.put({ owner, id, title, text, savedAt: new Date().toISOString() }))
}

export async function snapshots(owner: string): Promise<Snapshot[]> {
  verify(owner)
  const items = await operate('readonly', store => store.index('owner').getAll(owner))
  verify(owner)
  return items.sort((a, b) => b.savedAt.localeCompare(a.savedAt))
}

export function removeSnapshot(owner: string, id: string) {
  verify(owner)
  return operate('readwrite', store => store.delete([owner, id]))
}
