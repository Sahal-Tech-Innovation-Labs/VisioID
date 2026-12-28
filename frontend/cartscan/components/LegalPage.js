import Image from "next/image";
import Link from "next/link";
import { CONTACT_EMAIL, CONTACT_TEL, LEGAL_DATE, LEGAL_VERSION } from "@/lib/legal";

export function Contact() {
  return (
    <ul className="list-disc pl-5 space-y-1">
      <li>
        Téléphone :{" "}
        <a href={`tel:${CONTACT_TEL.replace(/\s/g, "")}`} className="text-[#1d4ed8] hover:underline">
          {CONTACT_TEL}
        </a>
      </li>
      {CONTACT_EMAIL && (
        <li>
          Email :{" "}
          <a href={`mailto:${CONTACT_EMAIL}`} className="text-[#1d4ed8] hover:underline">
            {CONTACT_EMAIL}
          </a>
        </li>
      )}
    </ul>
  );
}

export function Section({ titre, children }) {
  return (
    <section className="mt-7">
      <h2 className="text-base font-semibold text-[#0f1e3d] mb-2">{titre}</h2>
      <div className="space-y-2 text-sm text-gray-700 leading-relaxed">{children}</div>
    </section>
  );
}

export default function LegalPage({ titre, autre, children }) {
  return (
    <div className="min-h-screen bg-gray-100 sm:py-8 sm:px-4">
      <main className="bg-white sm:rounded-2xl shadow-sm w-full max-w-3xl mx-auto p-5 sm:p-10">
        <div className="flex items-center gap-3 pb-5 border-b border-gray-200">
          <div className="relative w-10 h-10 rounded-xl overflow-hidden shrink-0">
            <Image src="/icons/icon-192.png" alt="" fill sizes="40px" className="object-cover" />
          </div>
          <div>
            <p className="text-sm font-bold text-[#0f1e3d]">CNIScan</p>
            <p className="text-xs text-gray-500">Sahal Tech Innovation Labs</p>
          </div>
        </div>

        <h1 className="text-2xl font-bold text-[#0f1e3d] mt-6">{titre}</h1>
        <p className="text-xs text-gray-500 mt-1">Version {LEGAL_VERSION} du {LEGAL_DATE}</p>

        {children}

        <div className="mt-10 pt-5 border-t border-gray-200 flex flex-wrap gap-x-6 gap-y-2 text-sm font-semibold text-[#1d4ed8]">
          <Link href={autre.href} className="hover:underline">{autre.label}</Link>
          <Link href="/login" className="hover:underline">Retour à CNIScan</Link>
        </div>
      </main>
    </div>
  );
}
