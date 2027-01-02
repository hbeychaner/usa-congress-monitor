import { Text } from '@radix-ui/themes';
import { Link } from 'react-router-dom';

import type { MemberSummary } from '../shared/contracts/api';

/** A member with the party and state that tell people of the same name apart. */
export function MemberName({ member }: { member: MemberSummary }) {
  return (
    <>
      <Link to={`/members/${encodeURIComponent(member.bioguide_id)}`}>{member.display_name}</Link>{' '}
      <Text size="1" color="gray">{member.party} · {member.state}</Text>
    </>
  );
}
