import { Text } from '@radix-ui/themes';

/** What quotation marks do in a search of bills. */
export function PhraseHint() {
  return (
    <Text as="p" size="1" color="gray" mt="2">
      Put words in quotes to find exactly those words in that order, such as &ldquo;clean water act&rdquo;. Capital
      letters and punctuation make no difference.
    </Text>
  );
}
