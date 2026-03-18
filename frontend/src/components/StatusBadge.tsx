import { Badge } from "@/components/ui/badge";
import { StatusResponse } from "@/lib/types";

type Props = {
  status: StatusResponse | null;
};

export function StatusBadge({ status }: Props) {
  if (!status) {
    return <Badge variant="warning">Backend unavailable</Badge>;
  }

  if (status.indexed_chunks > 0) {
    return <Badge variant="success">{status.indexed_chunks} chunks indexed</Badge>;
  }

  return <Badge>No docs indexed yet</Badge>;
}

