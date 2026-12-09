import time
from smbus2 import SMBus


class ltr329:
    def __init__(self):
        self.addr = 0x29
        self.control = 0x80
        self.meas_rate = 0x85
        self.part_id = 0x86
        self.manufac_id = 0x87
        self.ch1_lower = 0x88
        self.ch1_upper = 0x89
        self.ch0_lower = 0x8A
        self.ch0_upper = 0x8B
        self.status = 0x8C
    
    def int_to_bin(self, n):
        ''' convert integer to binary string '''
        return f"{n:08b}"

    def bin_to_hex(self, bn):
        ''' convert binary to hex '''
        return int(hex(int(bn, 2)), 16)

    def sw_reset(self):
        with SMBus(1) as bus:
            bus.write_byte_data(self.addr, self.control, 0x02)
        time.sleep(1)
        
    def read_part_id(self):
        '''
        retrieve part id
         - default: 1010000
         - 7:4: Part ID
         - 3:0: Revision ID
        '''
        with SMBus(1) as bus:
            part_id = bus.read_byte_data(self.addr, self.part_id)
        return self.int_to_bin(part_id)


    def read_manufac_id(self):
        '''
        retrieve manufacturer id
         - default: 00000101
        '''
        with SMBus(1) as bus:
            manuf_id = bus.read_byte_data(self.addr, self.manufac_id)
        return self.int_to_bin(manuf_id)

    
    def read_data_status(self):
        '''
        retrieve data status
         - 1: measurement is complete and data is available in register
         - 0: set to 0 once data register is read
        '''
        with SMBus(1) as bus:
            data_status = bus.read_byte_data(self.addr, self.status)
        return data_status & 0x04

    
    def read_control_register(self):
        '''
        retrieve control register settings
         - default: 00000000
         - 7:5 : reserved
         - 4:2 : gain
         - 1 : software reset
         - 0 : mode
        ''' 
        with SMBus(1) as bus:
            control = bus.read_byte_data(self.addr, self.control)
        return self.int_to_bin(control)

    
    def read_meas_rate(self):
        '''
        retrieve measure rate and integration time
         - default: 00000011
         - 7:6 : reserved
         - 5:3 : integration time
         - 2:0 : measurement rate
        '''
        with SMBus(1) as bus:
            als_meas = bus.read_byte_data(self.addr, self.meas_rate)
        return self.int_to_bin(als_meas)

    
    def write_gain(self, gain=1):
        '''
        set ALS gain, this function also puts the sensor in active mode
        Available gain inputs: 1, 2, 4, 8, 48, 96
        '''
        with SMBus(1) as bus:
            match gain:
                case 1:
                    bus.write_byte_data(self.addr, self.control, 0x01)
                case 2:
                    bus.write_byte_data(self.addr, self.control, 0x05)
                case 4:
                    bus.write_byte_data(self.addr, self.control, 0x09)
                case 8:
                    bus.write_byte_data(self.addr, self.control, 0x0D)
                case 48:
                    bus.write_byte_data(self.addr, self.control, 0x19)
                case 96:
                    bus.write_byte_data(self.addr, self.control, 0x1D)
        time.sleep(0.1)

        
    def write_meas_rate(self, int_rate, meas_rate):
        '''
        adjust measurement and integrate rates,
        integration time must be less than or equal to measurement rate
        '''
        # ms(key) to binary(val)
        int_dict = {
            '100' : '000',
            '50' : '001',
            '200' : '010',
            '400' : '011',
            '150' : '100',
            '250' : '101',
            '300' : '110',
            '350' : '111'
            }
        meas_dict = {
            '50' : '000',
            '100' : '001',
            '200' : '010',
            '500' : '011',
            '1000' : '100',
            '2000' : '101'
            }

        if int(int_rate) > int(meas_rate):
            print('Integration rate must be less than or equal to measurement rate')
            return

        #print(int_dict[int_rate], meas_dict[meas_rate])
        # construct hexadecimal from inputs
        reserved = '00'
        bin_str = reserved+int_dict[int_rate]+meas_dict[meas_rate]
        hex_str = self.bin_to_hex(bin_str)
        with SMBus(1) as bus:
            bus.write_byte_data(self.addr, self.meas_rate, hex_str) 
        time.sleep(0.1)
        

    def read_data(self):
        '''
        all 4 data registers must be read, else no data will be available
        each register must be read from lowest to highest
        '''
        with SMBus(1) as bus:
            ch1_lower = bus.read_byte_data(self.addr, self.ch1_lower)
            ch1_upper = bus.read_byte_data(self.addr, self.ch1_upper)
            ch0_lower = bus.read_byte_data(self.addr, self.ch0_lower)
            ch0_upper = bus.read_byte_data(self.addr, self.ch0_upper)

        # from datasheet:
        ch1 = int(ch1_upper) << 8 | int(ch1_lower)
        ch0 = int(ch0_upper) << 8 | int(ch0_lower)

        return ch1, ch0

    def read_ltr(self):
        '''
        ch0 : Visible + Infrared
        ch1 : Infrared
        '''
        while True:
            data_status = self.read_data_status()
            if data_status == 4:
                ch1, ch0 = self.read_data()
                return ch1, ch0, data_status
            time.sleep(0.05)


class lookup:
    int_rate = {
        '000' : 100,
        '001' : 50,
        '010' : 200,
        '011' : 400,
        '100' : 150,
        '101' : 250,
        '110' : 300,
        '111' : 350
        }

    meas_rate = {
        '000' : 50,
        '001' : 100,
        '010' : 200,
        '011' : 500,
        '100' : 1000,
        '101' : 2000
        }

    gain_set = {
        '000' : 1,
        '001' : 2,
        '010' : 4,
        '011' : 8,
        '110' : 48,
        '111' : 96
        }
