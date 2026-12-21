import { Bell, CircleHelp, House, LibraryBig, Search, User, Users } from "lucide-react";

export const navItems = [
  { key: "home", to: "/", icon: House, dock: true },
  { key: "search", to: "/search", icon: Search, dock: true },
  { key: "communities", to: "/communities", icon: Users, dock: true },
  { key: "questions", to: "/questions", icon: CircleHelp, dock: false },
  { key: "library", to: "/library", icon: LibraryBig, dock: true },
  { key: "notifications", to: "/notifications", icon: Bell, dock: true },
  { key: "profile", to: "/profile", icon: User, dock: false },
] as const;
