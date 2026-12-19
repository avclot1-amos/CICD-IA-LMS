<?php
declare(strict_types=1);
use PHPUnit\Framework\TestCase;
final class GatesTest extends TestCase {
    public function testCertificateRequiresAllThreeInputs(): void {
        foreach([0,79,80,100] as $s) foreach([0,1] as $a) foreach([0,1] as $p)
            self::assertSame($s>=80 && $a===1 && $p===1,certificateEligible(['score'=>$s,'attendance'=>$a,'practical'=>$p]));
    }
    public function testIndependentClosure(): void {
        self::assertFalse(validTransition('RETEST','CLOSED','auditor',8,8,'RT-1'));
        self::assertTrue(validTransition('RETEST','CLOSED','auditor',8,9,'RT-1'));
        self::assertFalse(validTransition('OPEN','CLOSED','auditor',8,9,'RT-1'));
        self::assertFalse(validTransition('RETEST','CLOSED','risk_owner',8,9,'RT-1'));
        self::assertFalse(validTransition('RETEST','CLOSED','auditor',8,9,''));
    }
    public function testOwnerHandoff(): void {
        self::assertTrue(validTransition('OPEN','RETEST','risk_owner',8,8,'CA-1'));
        self::assertFalse(validTransition('OPEN','RETEST','risk_owner',8,9,'CA-1'));
    }
    public function testEscapingAndCsrf(): void {
        self::assertSame('&lt;script&gt;&quot;&#039;&amp;',e('<script>"\'&'));
        self::assertTrue(csrfValid('abc','abc'));
        self::assertFalse(csrfValid('',''));self::assertFalse(csrfValid('abc',['abc']));
        self::assertFalse(csrfValid('abc','bad'));self::assertFalse(allowedRole('learner',['registrar']));
    }
    public function testMalformedBinaryRejected(): void { $this->expectException(InvalidArgumentException::class);jsonBytes('%%%'); }
}
