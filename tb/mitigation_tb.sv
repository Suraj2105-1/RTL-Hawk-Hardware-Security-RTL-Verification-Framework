// ==============================================================================
// Testbench: mitigation_tb
// Description: Verification testbench for fault-mitigated cryptographic core.
// Evaluates alarm generation and output suppression upon fault detection.
// ==============================================================================

`timescale 1ns/1ps

module mitigation_tb;

logic clk;
logic rst;
logic start;

logic [7:0] plaintext;
logic [7:0] key;

logic       fault_enable;
logic [1:0] fault_type;
logic [2:0] fault_bit;

logic [7:0] ciphertext;
logic       valid;
logic       fault_detected;

crypto_mitigated dut (
    .clk(clk),
    .rst(rst),
    .start(start),
    .plaintext(plaintext),
    .key(key),
    .fault_enable(fault_enable),
    .fault_type(fault_type),
    .fault_bit(fault_bit),
    .ciphertext(ciphertext),
    .valid(valid),
    .fault_detected(fault_detected)
);

always #5 clk = ~clk;

initial begin
    clk          = 0;
    rst          = 1;
    start        = 0;
    plaintext    = 8'h3A;
    key          = 8'h5C;
    fault_enable = 0;
    fault_type   = 2'b00;
    fault_bit    = 3'b000;

    #20;
    rst = 0;

    // Test 1: Normal run without faults
    start = 1;
    #10;
    start = 0;
    #20;
    $display("[MITIGATION_TEST 1 - Clean] Ciphertext=%h, Valid=%b, Alarm=%b", ciphertext, valid, fault_detected);

    // Test 2: Injected fault run
    start = 1;
    #10;
    start = 0;
    fault_enable = 1;
    fault_type   = 2'b01; // Bit flip
    fault_bit    = 3'd2;
    #10;
    fault_enable = 0;
    #10;
    $display("[MITIGATION_TEST 2 - Faulted] Ciphertext=%h, Valid=%b, Alarm=%b", ciphertext, valid, fault_detected);

    #30;
    $finish;
end

endmodule
