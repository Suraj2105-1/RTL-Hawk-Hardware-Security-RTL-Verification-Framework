// ==============================================================================
// Testbench: crypto_tb
// Description: Baseline functional testbench for crypto_core.
// Generates simulation/normal.vcd for GTKWave waveform inspection.
// ==============================================================================

`timescale 1ns/1ps

module crypto_tb;

logic clk;
logic rst;
logic start;

logic [7:0] plaintext;
logic [7:0] key;

logic       fault_enable;
logic [1:0] fault_type;
logic [2:0] fault_bit;

logic [7:0] state_reg_out;
logic [7:0] substituted_out;
logic [7:0] ciphertext;
logic       valid;

crypto_core dut (
    .clk(clk),
    .rst(rst),
    .start(start),
    .plaintext(plaintext),
    .key(key),
    .fault_enable(fault_enable),
    .fault_type(fault_type),
    .fault_bit(fault_bit),
    .state_reg_out(state_reg_out),
    .substituted_out(substituted_out),
    .ciphertext(ciphertext),
    .valid(valid)
);

// Clock generation: 100MHz (10ns period)
always #5 clk = ~clk;

initial begin
    $dumpfile("simulation/normal.vcd");
    $dumpvars(0, crypto_tb);

    clk          = 0;
    rst          = 1;
    start        = 0;
    plaintext    = 8'h00;
    key          = 8'h00;
    fault_enable = 0;
    fault_type   = 2'b00;
    fault_bit    = 3'b000;

    #20;
    rst = 0;

    // Test Vector 1: Plaintext = 0x3A, Key = 0x5C
    // Key mixing: 0x3A ^ 0x5C = 0x66
    // S-Box(0x66) default fallback: 0x66 ^ 0xA5 = 0xC3
    // Output mixing: 0xC3 ^ 0x5C = 0x9F
    plaintext = 8'h3A;
    key       = 8'h5C;
    start     = 1;

    #10;
    start     = 0;

    #20;
    $display("[BASELINE] Plaintext=%h, Key=%h -> Ciphertext=%h, Valid=%b", plaintext, key, ciphertext, valid);

    // Test Vector 2: Plaintext = 0x01, Key = 0x00
    // Key mixing: 0x01 ^ 0x00 = 0x01
    // S-Box(0x01) table lookup: 0x7C
    // Output mixing: 0x7C ^ 0x00 = 0x7C
    plaintext = 8'h01;
    key       = 8'h00;
    start     = 1;

    #10;
    start     = 0;

    #20;
    $display("[BASELINE] Plaintext=%h, Key=%h -> Ciphertext=%h, Valid=%b", plaintext, key, ciphertext, valid);

    #30;
    $finish;
end

endmodule
