import * as React from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { X } from "lucide-react";

import { cn } from "@/lib/utils";

export const Sheet = Dialog.Root;
export const SheetTrigger = Dialog.Trigger;
export const SheetClose = Dialog.Close;

export function SheetContent({
  className,
  children,
  ...props
}: React.ComponentProps<typeof Dialog.Content>) {
  return (
    <Dialog.Portal>
      <Dialog.Overlay className="fixed inset-0 bg-slate-950/25 backdrop-blur-sm" />
      <Dialog.Content
        className={cn(
          "fixed right-0 top-0 h-full w-full max-w-md border-l border-slate-200 bg-white p-6 shadow-2xl outline-none",
          className,
        )}
        {...props}
      >
        {children}
        <Dialog.Close className="absolute right-4 top-4 rounded-full p-2 text-slate-500 hover:bg-slate-100">
          <X className="h-4 w-4" />
        </Dialog.Close>
      </Dialog.Content>
    </Dialog.Portal>
  );
}

export const SheetHeader = ({ className, ...props }: React.ComponentProps<"div">) => (
  <div className={cn("flex flex-col gap-1", className)} {...props} />
);

export const SheetTitle = ({ className, ...props }: React.ComponentProps<typeof Dialog.Title>) => (
  <Dialog.Title className={cn("text-lg font-semibold text-slate-950", className)} {...props} />
);

export const SheetDescription = ({
  className,
  ...props
}: React.ComponentProps<typeof Dialog.Description>) => (
  <Dialog.Description className={cn("text-sm text-slate-600", className)} {...props} />
);

