"""Interactive CLI Wizard and Menu Surface for Brave Automation (baa).

Manages interactive terminal menus, dynamic input prompts, and action dispatch.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from modules.shared.src.taxonomy_common_constant import SUPPORTED_BROWSERS
from modules.shared.src.utility_common_logger import logger


class _MenuExit(Exception):
    """Internal sentinel exception for exiting interactive menu."""


class CliInteractiveWizard:
    """Controller for the interactive terminal menu and prompts."""

    def __init__(self, surface: Any) -> None:
        self._surface = surface

    def _prompt(self, message: str, default: str = "") -> str:
        """Prompt user for a string value with optional default."""
        suffix = f" [{default}]" if default else ""
        try:
            val = input(f"{message}{suffix}: ").strip()
            return val if val else default
        except (EOFError, KeyboardInterrupt):
            raise _MenuExit from None

    def _prompt_bool(self, message: str, default: bool = False) -> bool:
        """Prompt user for a boolean (yes/no) value."""
        default_str = "Y/n" if default else "y/N"
        try:
            val = input(f"{message} [{default_str}]: ").strip().lower()
            if not val:
                return default
            return val in ("y", "yes", "1", "true")
        except (EOFError, KeyboardInterrupt):
            raise _MenuExit from None

    def _pause(self) -> None:
        """Pause until user presses Enter."""
        try:
            input("\nTekan [Enter] untuk melanjutkan...")
        except (EOFError, KeyboardInterrupt):
            pass

    def _interactive_profile_menu(self) -> None:
        """Submenu for profile management."""
        while True:
            print("\n--- Manajemen Profil ---")
            print("  1. List Profiles (Bandingkan Local State & profile.csv)")
            print("  2. Ensure / Buat Profil (Buat profil dari profile.csv)")
            print("  0. Kembali ke Menu Utama")
            choice = self._prompt("Pilih aksi", "1")
            if choice == "0":
                break
            if choice == "1":
                csv_path = self._prompt("Path ke profile.csv", "profile.csv")
                browser = self._prompt("Target browser (brave/chrome/edge/chromium)", "brave")
                if browser not in SUPPORTED_BROWSERS:
                    browser = "brave"
                args = argparse.Namespace(csv=csv_path, browser=browser)
                try:
                    self._surface.cmd_profile_list(args)
                except Exception as exc:
                    logger.error(f"Error: {exc}")
                self._pause()
            elif choice == "2":
                csv_path = self._prompt("Path ke profile.csv", "profile.csv")
                browser = self._prompt("Target browser (brave/chrome/edge/chromium)", "brave")
                if browser not in SUPPORTED_BROWSERS:
                    browser = "brave"
                names_raw = self._prompt("Nama profil spesifik (kosongkan untuk semua di CSV)", "")
                names = names_raw.split() if names_raw else []
                dry_run = self._prompt_bool("Dry run (simulasi)?", False)
                force_yes = self._prompt_bool("Force / Lewati prompt keamanan?", False)
                args = argparse.Namespace(
                    csv=csv_path,
                    browser=browser,
                    names=names,
                    dry_run=dry_run,
                    yes=force_yes,
                )
                try:
                    self._surface.cmd_profile_ensure(args)
                except Exception as exc:
                    logger.error(f"Error: {exc}")
                self._pause()
            else:
                print("Pilihan tidak valid.")

    def _interactive_password_menu(self) -> None:
        """Submenu for password management."""
        while True:
            print("\n--- Manajemen Password ---")
            print("  1. Generate Password CSVs (Chromium native format)")
            print("  2. List Credentials (Tampilkan kredensial di profile.csv)")
            print("  3. Import & Inspect Password CSV (Validasi passwords.csv)")
            print("  0. Kembali ke Menu Utama")
            choice = self._prompt("Pilih aksi", "1")
            if choice == "0":
                break
            if choice == "1":
                csv_path = self._prompt("Path ke profile.csv", "profile.csv")
                all_dir = self._prompt("Direktori all_passwords.csv", "password_manager")
                prof_dir = self._prompt("Direktori per-profile CSV", "profile_passwords")
                args = argparse.Namespace(csv=csv_path, all_dir=all_dir, profile_dir=prof_dir)
                try:
                    self._surface.cmd_password_generate(args)
                except Exception as exc:
                    logger.error(f"Error: {exc}")
                self._pause()
            elif choice == "2":
                csv_path = self._prompt("Path ke profile.csv atau passwords.csv", "profile.csv")
                args = argparse.Namespace(csv=csv_path)
                try:
                    self._surface.cmd_password_list(args)
                except Exception as exc:
                    logger.error(f"Error: {exc}")
                self._pause()
            elif choice == "3":
                csv_path = self._prompt("Path ke passwords.csv", "passwords.csv")
                args = argparse.Namespace(csv=csv_path)
                try:
                    self._surface.cmd_password_import(args)
                except Exception as exc:
                    logger.error(f"Error: {exc}")
                self._pause()
            else:
                print("Pilihan tidak valid.")

    def _interactive_google_menu(self) -> None:
        """Submenu for Google automation."""
        while True:
            print("\n--- Google Automation ---")
            print("  1. Google Login (Login otomatis dari profile.csv)")
            print("  2. Google Logout (Logout profil tertentu)")
            print("  3. List Saved Sessions (Tampilkan sesi tersimpan)")
            print("  4. Clear Saved Sessions (Hapus cookie sesi)")
            print("  0. Kembali ke Menu Utama")
            choice = self._prompt("Pilih aksi", "1")
            if choice == "0":
                break
            if choice == "1":
                csv_path = self._prompt("Path ke profile.csv", "profile.csv")
                prof_name = self._prompt("Profil target spesifik (kosongkan untuk semua)", "")
                headless = self._prompt_bool("Headless mode (tanpa GUI browser)?", False)
                delay_str = self._prompt("Delay antar profil dalam detik", "2.0")
                no_session = self._prompt_bool("Jangan simpan sesi cookies?", False)
                try:
                    delay = float(delay_str)
                except ValueError:
                    delay = 2.0
                args = argparse.Namespace(
                    csv=csv_path,
                    profile_name=prof_name or None,
                    headless=headless,
                    delay=delay,
                    no_session=no_session,
                )
                try:
                    self._surface.cmd_google_login(args)
                except Exception as exc:
                    logger.error(f"Error: {exc}")
                self._pause()
            elif choice == "2":
                prof_name = self._prompt("Nama profil yang ingin di-logout", "")
                if not prof_name:
                    print("Nama profil wajib diisi untuk logout.")
                    continue
                headless = self._prompt_bool("Headless mode (tanpa GUI browser)?", False)
                args = argparse.Namespace(profile_name=prof_name, headless=headless)
                try:
                    self._surface.cmd_google_logout(args)
                except Exception as exc:
                    logger.error(f"Error: {exc}")
                self._pause()
            elif choice == "3":
                args = argparse.Namespace()
                try:
                    self._surface.cmd_google_session_list(args)
                except Exception as exc:
                    logger.error(f"Error: {exc}")
                self._pause()
            elif choice == "4":
                prof_name = self._prompt("Profil tertentu yang dihapus (kosongkan untuk semua)", "")
                yes = self._prompt_bool("Konfirmasi hapus sesi?", False)
                args = argparse.Namespace(profile_name=prof_name or None, yes=yes)
                try:
                    self._surface.cmd_google_session_clear(args)
                except Exception as exc:
                    logger.error(f"Error: {exc}")
                self._pause()
            else:
                print("Pilihan tidak valid.")

    def _interactive_workspace_menu(self) -> None:
        """Submenu for workspace initialization."""
        target_dir = self._prompt("Direktori target workspace", ".")
        args = argparse.Namespace(target_dir=Path(target_dir).expanduser())
        try:
            self._surface.cmd_init(args)
        except Exception as exc:
            logger.error(f"Error: {exc}")
        self._pause()

    def run(self) -> None:
        """Run interactive loop."""
        print("=" * 60)
        print("  Brave Profile & Password Manager Automation (baa)")
        print("  Mode Interaktif")
        print("=" * 60)

        while True:
            print("\n[Menu Utama]")
            print("  1. Manajemen Profil (List & Ensure Profiles)")
            print("  2. Manajemen Password (Generate & Validate CSV)")
            print("  3. Google Automation (Login, Logout & Sessions)")
            print("  4. Inisialisasi Workspace (baa init)")
            print("  5. Deteksi Cepat Profil Browser (baa --list)")
            print("  6. Petunjuk / Bantuan CLI")
            print("  0. Keluar")

            try:
                choice = self._prompt("Pilih menu [0-6]", "1")
            except _MenuExit:
                print("\nKeluar dari mode interaktif.")
                break

            try:
                if choice in ("0", "q", "exit"):
                    print("Terima kasih telah menggunakan baa!")
                    break
                if choice == "1":
                    self._interactive_profile_menu()
                elif choice == "2":
                    self._interactive_password_menu()
                elif choice == "3":
                    self._interactive_google_menu()
                elif choice == "4":
                    self._interactive_workspace_menu()
                elif choice == "5":
                    self._surface.cmd_list(argparse.Namespace())
                    self._pause()
                elif choice == "6":
                    print("\nPetunjuk Perintah CLI baa:")
                    print("  baa --list                         : Deteksi profil Brave pada sistem")
                    print("  baa init [--dir PATH]              : Inisialisasi workspace & symlink XDG")
                    print("  baa profile list [--csv PATH]      : Bandingkan profil sistem & profile.csv")
                    print("  baa profile ensure [--csv PATH]    : Buat profil dari profile.csv")
                    print("  baa password generate [--csv PATH] : Ekspor CSV password format Chromium")
                    print("  baa password list [--csv PATH]     : Tampilkan kredensial yang terdaftar")
                    print("  baa password import [--csv PATH]   : Validasi file CSV password Chromium")
                    print("  baa google login [--csv PATH]      : Otomatisasi Google login")
                    print("  baa google logout --profile NAME   : Otomatisasi Google logout")
                    print("  baa google session list|clear      : Kelola cookie sesi Google")
                    print("  baa interactive (atau baa -i)      : Buka menu interaktif ini")
                    self._pause()
                else:
                    print("Pilihan tidak valid, silakan masukkan angka 0-6.")
            except _MenuExit:
                print("\nKembali ke menu utama.")


def run_interactive_wizard(surface: Any) -> None:
    """Instantiate and run the interactive CLI wizard."""
    wizard = CliInteractiveWizard(surface)
    wizard.run()

